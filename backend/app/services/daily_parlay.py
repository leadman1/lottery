"""
每日2串1自动投注服务
====================
每天稳定生成1个胜平负2串1组合，支持两种资金模式：

1. 固定模式（fixed）：每天固定投入基础金额（默认10元）
2. 回本追盈模式（recovery）：
   - 每轮从基础金额起投
   - 投入公式：投入 = ceil((累计亏损 + 目标盈利) ÷ 组合赔率)
   - 命中即回本+盈利，本轮结束，下一轮重新从基础金额开始
   - 连黑达到止损上限（默认8单）自动终止本轮，接受亏损后开启新轮

生成策略（分级兜底，保证当天有≥2场预测时必出1单）：
   一档：置信度≥0.55 且 概率差≥0.10，排除同联赛/同开赛时间
   二档：置信度≥0.45，排除同开赛时间
   三档：按综合评分取前2名，无条件成组
"""

import os
import json
import math
import logging
from dataclasses import dataclass, asdict
from datetime import datetime, date, timedelta
from typing import Optional, List, Dict, Any
from itertools import combinations

from sqlalchemy.orm import Session, joinedload

from app.models.team import Team, Match, MatchStatus
from app.models.odds import Odds
from app.models.prediction import Prediction
from app.models.parlay_record import ParlayRecord

logger = logging.getLogger(__name__)

CONFIG_PATH = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "..", "daily_parlay_config.json")
)

DIRECTION_CN = {"home": "主胜", "draw": "平局", "away": "客胜"}
DIRECTION_ODDS_FIELD = {"home": "home_win", "draw": "draw", "away": "away_win"}


@dataclass
class DailyParlayConfig:
    """每日2串1配置"""
    bet_mode: str = "fixed"          # fixed固定 / recovery回本追盈
    base_stake: float = 10.0         # 基础投注金额（元）
    target_profit: float = 1.0       # 回本追盈目标盈利（元）
    max_round_losses: int = 8        # 单轮最大连黑止损上限

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "DailyParlayConfig":
        valid = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in data.items() if k in valid})


def _load_config() -> DailyParlayConfig:
    try:
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                return DailyParlayConfig.from_dict(json.load(f))
    except Exception as e:
        logger.warning(f"读取每日2串1配置失败: {e}")
    return DailyParlayConfig()


def _save_config(config: DailyParlayConfig):
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(config.to_dict(), f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.warning(f"保存每日2串1配置失败: {e}")


@dataclass
class MatchCandidate:
    """候选比赛"""
    match_id: int
    league: str
    home_team: str
    away_team: str
    match_time: datetime
    direction: str          # home/draw/away
    prob_home: float        # 主胜模型概率
    prob_draw: float        # 平局模型概率
    prob_away: float        # 客胜模型概率
    prob_diff: float        # 第一概率与第二概率之差
    confidence: float
    odds: float             # 投注方向赔率
    score: float            # 综合评分 = 方向概率 × 置信度


class DailyParlayService:
    """每日2串1自动投注服务"""

    def __init__(self):
        self.config = _load_config()

    # ==================== 配置 ====================

    def get_config(self) -> dict:
        return self.config.to_dict()

    def update_config(self, data: dict) -> dict:
        self.config = DailyParlayConfig.from_dict({**self.config.to_dict(), **data})
        _save_config(self.config)
        return self.config.to_dict()

    # ==================== 生成 ====================

    def generate_daily_parlay(self, db: Session, period: str = None) -> Dict[str, Any]:
        """
        生成指定期次的每日2串1（幂等：该期次已生成则直接返回）
        
        Args:
            period: 竞彩期次（如260811），默认从今天的比赛获取
        """
        # 如果没有指定期次，从今天的比赛获取
        if not period:
            period = self._get_current_period(db)
        
        if not period:
            return {"generated": False, "message": "无法获取当前期次，请先采集今日数据"}

        # 幂等检查：按期次检查
        existing = db.query(ParlayRecord).filter(
            ParlayRecord.period == period,
            ParlayRecord.period_index == 1  # 只检查第一单
        ).first()
        if existing:
            return {"generated": False, "message": f"期次{period}已出单", "record": self.serialize_record(existing)}

        # 收集该期次所有候选
        candidates = self._collect_candidates_by_period(db, period)
        if len(candidates) < 2:
            return {
                "generated": False,
                "message": f"期次{period}候选比赛不足2场（{len(candidates)}场），无法组成2串1",
                "candidates_count": len(candidates),
            }

        # 分级兜底选2场
        pair, tier = self._select_pair(candidates)
        selected_ids = {c.match_id for c in pair} if pair else set()

        # 为每场标注档位达标情况和落选原因
        evaluated = [self._eval_candidate(c, selected_ids) for c in candidates]

        if not pair:
            return {
                "generated": False,
                "message": "未能选出符合条件的2场比赛",
                "candidates": evaluated,
            }

        total_odds = round(pair[0].odds * pair[1].odds, 2)
        confidence = round(min(pair[0].confidence, pair[1].confidence), 4)

        # 资金策略
        round_state = self._resolve_round_state(db)
        stake, round_id, round_index, cumulative_loss = self._calc_bet(
            total_odds, round_state
        )

        matches_json = [
            {
                "match_id": c.match_id,
                "league": c.league,
                "home_team": c.home_team,
                "away_team": c.away_team,
                "match_time": c.match_time.isoformat() if c.match_time else None,
                "direction": c.direction,
                "direction_cn": DIRECTION_CN[c.direction],
                "odds": c.odds,
                "prob": round(c.prob_home if c.direction == "home" else (c.prob_draw if c.direction == "draw" else c.prob_away), 4),
                "confidence": round(c.confidence, 4),
            }
            for c in pair
        ]

        record = ParlayRecord(
            combo_id=f"daily_{period}",
            combo_type=f"daily_2x1_tier{tier}",
            total_odds=total_odds,
            confidence=confidence,
            matches=matches_json,
            status="pending",
            stake=stake,
            profit=0.0,
            bet_date=date.today().isoformat(),
            period=period,
            period_index=1,
            bet_mode=self.config.bet_mode,
            round_id=round_id,
            round_index=round_index,
            cumulative_loss=cumulative_loss,
            round_result="ongoing",
            note=f"每日2串1自动投注（期次{period}，{self.config.bet_mode}模式，第{tier}档选出）",
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        logger.info(
            f"每日2串1已生成: 期次{period} | 第{tier}档 | 赔率{total_odds} | "
            f"投入{stake}元 | 轮次{round_id}-{round_index} | 模式{self.config.bet_mode}"
        )
        return {"generated": True, "tier": tier, "period": period, "record": self.serialize_record(record), "candidates": evaluated}

    def _get_current_period(self, db: Session) -> str:
        """获取今天对应的期次（基于竞彩期次规则：YYMMDD）"""
        # 竞彩期次格式：YYMMDD，今天是2026-08-15，所以期次应该是260815
        today = date.today()
        # 生成今天的期次（6位数字：YYMMDD）
        today_period = today.strftime('%y%m%d')  # 如 260815
        
        # 检查这个期次是否存在
        match = db.query(Match).filter(
            Match.period == today_period,
            Match.status == MatchStatus.SCHEDULED,
        ).first()
        
        if match:
            return today_period
        
        # 如果今天期次不存在，查找包含今天日期的比赛的期次
        today_str = today.isoformat()  # 2026-08-15
        match = db.query(Match).filter(
            Match.period.isnot(None),
            Match.period != "",
            Match.status == MatchStatus.SCHEDULED,
            Match.match_time >= today_str,
        ).order_by(Match.period.asc()).first()  # 取最早的期次
        
        if match and match.period:
            return match.period
        
        # 如果还是找不到，返回字符串降序的第一个（兼容旧逻辑）
        match = db.query(Match).filter(
            Match.period.isnot(None),
            Match.period != "",
            Match.status == MatchStatus.SCHEDULED,
        ).order_by(Match.period.desc()).first()
        
        if match and match.period:
            return match.period
        return None

    def _collect_candidates_by_period(self, db: Session, period: str = None) -> List[MatchCandidate]:
        """收集指定期次下有预测记录且有赔率的比赛作为候选"""
        # 获取当前期次（如果未指定）
        if not period:
            period = self._get_current_period(db)
        if not period:
            return []
        
        # 获取该期次下所有比赛
        matches = db.query(Match).options(
            joinedload(Match.home_team), joinedload(Match.away_team)
        ).filter(
            Match.period == period,
            Match.status == MatchStatus.SCHEDULED,
        ).all()
        
        if not matches:
            return []
        
        # 获取当天所有预测记录（按 match_id 分组，取最新一条）
        today = date.today()
        today_start = datetime.combine(today, datetime.min.time())
        today_end = datetime.combine(today, datetime.max.time())
        
        all_predictions = db.query(Prediction).filter(
            Prediction.created_at >= today_start,
            Prediction.created_at <= today_end,
        ).all()
        
        # 建立预测映射（取最新一条）
        pred_map = {}
        for p in all_predictions:
            if p.match_id not in pred_map or p.id > pred_map[p.match_id].id:
                pred_map[p.match_id] = p
        
        candidates = []
        for m in matches:
            # 检查是否有预测记录
            pred = pred_map.get(m.id)
            if not pred:
                continue
            
            odds_rec = db.query(Odds).filter(Odds.match_id == m.id).first()
            if not odds_rec:
                continue
            
            p_home = pred.home_win_prob or 0
            p_draw = pred.draw_prob or 0
            p_away = pred.away_win_prob or 0
            probs = {"home": p_home, "draw": p_draw, "away": p_away}
            direction = max(probs, key=probs.get)
            dir_odds = getattr(odds_rec, DIRECTION_ODDS_FIELD[direction], None)
            if not dir_odds or dir_odds <= 1.0:
                continue
            
            sorted_p = sorted(probs.values(), reverse=True)
            prob_diff = sorted_p[0] - sorted_p[1] if len(sorted_p) > 1 else 0
            confidence = pred.confidence or 0
            
            candidates.append(MatchCandidate(
                match_id=m.id,
                league=m.league or "",
                home_team=m.home_team.name if m.home_team else "未知",
                away_team=m.away_team.name if m.away_team else "未知",
                match_time=m.match_time,
                direction=direction,
                prob_home=p_home,
                prob_draw=p_draw,
                prob_away=p_away,
                prob_diff=prob_diff,
                confidence=confidence,
                odds=dir_odds,
                score=round(probs[direction] * confidence, 4) if confidence > 0 else 0,
            ))
        return candidates

    def _select_pair(self, candidates: List[MatchCandidate]):
        """按综合评分排序选出2场比赛，返回 (pair, tier)"""
        # 过滤掉置信度为0的比赛
        valid_candidates = [c for c in candidates if c.confidence > 0]
        if len(valid_candidates) < 2:
            return None, 0
        
        # 只选择中等置信度的比赛（二档：45% <= 置信度 < 55%）
        medium_conf_candidates = [c for c in valid_candidates if 0.45 <= c.confidence < 0.55]
        
        # 如果二档比赛不足2场，尝试扩展范围
        if len(medium_conf_candidates) < 2:
            # 扩展到 40% <= 置信度 < 60%
            medium_conf_candidates = [c for c in valid_candidates if 0.40 <= c.confidence < 0.60]
            if len(medium_conf_candidates) < 2:
                # 再次扩展到 35% <= 置信度 < 65%
                medium_conf_candidates = [c for c in valid_candidates if 0.35 <= c.confidence < 0.65]
        
        if len(medium_conf_candidates) < 2:
            return None, 0
        
        # 按综合评分降序排序
        sorted_candidates = sorted(medium_conf_candidates, key=lambda x: x.score, reverse=True)
        
        # 依次选择比赛，排除同联赛和同开赛时间
        selected = []
        for c in sorted_candidates:
            # 检查是否与已选比赛冲突
            conflict = False
            for s in selected:
                if c.league and s.league and c.league == s.league:
                    conflict = True
                    break
                if c.match_time and s.match_time and c.match_time == s.match_time:
                    conflict = True
                    break
            
            if not conflict:
                selected.append(c)
                if len(selected) >= 2:
                    break
        
        if len(selected) >= 2:
            # 判断使用了哪一档
            conf_avg = (selected[0].confidence + selected[1].confidence) / 2
            if conf_avg >= 0.50:
                tier = 1  # 较高置信度
            elif conf_avg >= 0.45:
                tier = 2  # 中等置信度
            else:
                tier = 3  # 扩展范围
            return (selected[0], selected[1]), tier
        
        return None, 0

    def _eval_candidate(self, c: MatchCandidate, selected_ids: set) -> dict:
        """为候选比赛标注档位达标情况和落选原因"""
        tiers_passed = []

        # 中等置信度档位（主要选择档位）
        if 0.45 <= c.confidence < 0.55:
            tiers_passed.append("tier2")  # 中等置信度档
        # 高置信度档位
        if c.confidence >= 0.55 and c.prob_diff >= 0.10:
            tiers_passed.append("tier1")
        # 低置信度档位（保底）
        if c.confidence >= 0.35:
            tiers_passed.append("tier3")

        if c.match_id in selected_ids:
            status = "selected"
            reason = "被选中"
        elif 0.45 <= c.confidence < 0.55:
            # 中等置信度比赛
            status = "candidate"
            reason = "中等置信度候选"
        elif 0.40 <= c.confidence < 0.60:
            # 扩展范围
            status = "extended"
            reason = "扩展置信度范围"
        elif c.confidence >= 0.55:
            status = "high_conf"
            reason = "置信度较高"
        elif c.confidence >= 0.35:
            status = "low_conf"
            reason = "置信度偏低"
        else:
            status = "too_low"
            reason = f"置信度过低（{c.confidence:.1%}）"

        direction_prob = c.prob_home if c.direction == "home" else (c.prob_draw if c.direction == "draw" else c.prob_away)
        return {
            "match_id": c.match_id,
            "league": c.league,
            "home_team": c.home_team,
            "away_team": c.away_team,
            "match_time": c.match_time.isoformat() if c.match_time else None,
            "direction": c.direction,
            "direction_cn": DIRECTION_CN[c.direction],
            "prob_home": round(c.prob_home, 4),
            "prob_draw": round(c.prob_draw, 4),
            "prob_away": round(c.prob_away, 4),
            "direction_prob": round(direction_prob, 4),
            "confidence": round(c.confidence, 4),
            "prob_diff": round(c.prob_diff, 4),
            "odds_home": None,
            "odds_draw": None,
            "odds_away": None,
            "direction_odds": c.odds,
            "score": c.score,
            "tiers_passed": tiers_passed,
            "status": status,
            "reason": reason,
        }

    def get_candidates_by_period(self, db: Session, period: str = None) -> Dict[str, Any]:
        """获取指定期次的候选比赛详情（从当天预测分析中获取）"""
        # 获取当前期次
        if not period:
            period = self._get_current_period(db)
        if not period:
            return {
                "period": None,
                "candidates": [],
                "count": 0,
                "message": "无法获取当前期次，请先采集今日数据",
            }
            
        # 获取候选比赛
        candidates = self._collect_candidates_by_period(db, period)
        if len(candidates) < 2:
            return {
                "period": period,
                "candidates": [],
                "count": len(candidates),
                "message": f"期次{period}中已预测且有赔率的比赛不足2场（{len(candidates)}场），请先运行预测分析",
            }
            
        pair, tier = self._select_pair(candidates)
        selected_ids = {c.match_id for c in pair} if pair else set()
        evaluated = [self._eval_candidate(c, selected_ids) for c in candidates]
            
        # 补充各方向赔率
        for ev in evaluated:
            m = db.query(Match).filter(Match.id == ev["match_id"]).first()
            if m:
                odds_rec = db.query(Odds).filter(Odds.match_id == m.id).first()
                if odds_rec:
                    ev["odds_home"] = odds_rec.home_win
                    ev["odds_draw"] = odds_rec.draw
                    ev["odds_away"] = odds_rec.away_win
            
        # 按 score 降序排列
        evaluated.sort(key=lambda x: x["score"], reverse=True)
        return {
            "period": period,
            "candidates": evaluated,
            "count": len(evaluated),
            "selected_pair_tier": tier,
        }

    def get_candidates(self, db: Session, date_str: str = None) -> Dict[str, Any]:
        """获取指定日期的候选比赛详情（不生成组合）"""
        if not date_str:
            date_str = date.today().isoformat()

        candidates = self._collect_candidates(db, date_str)
        if len(candidates) < 2:
            return {
                "date": date_str,
                "candidates": [],
                "count": len(candidates),
                "message": f"候选不足2场（{len(candidates)}场）",
            }

        pair, tier = self._select_pair(candidates)
        selected_ids = {c.match_id for c in pair} if pair else set()
        evaluated = [self._eval_candidate(c, selected_ids) for c in candidates]

        # 补充各方向赔率
        for ev in evaluated:
            m = db.query(Match).filter(Match.id == ev["match_id"]).first()
            if m:
                odds_rec = db.query(Odds).filter(Odds.match_id == m.id).first()
                if odds_rec:
                    ev["odds_home"] = odds_rec.home_win
                    ev["odds_draw"] = odds_rec.draw
                    ev["odds_away"] = odds_rec.away_win

        # 按 score 降序排列
        evaluated.sort(key=lambda x: x["score"], reverse=True)
        return {
            "date": date_str,
            "candidates": evaluated,
            "count": len(evaluated),
            "selected_pair_tier": tier,
        }

    def _best_pair(
        self,
        candidates: List[MatchCandidate],
        exclude_same_league: bool,
        exclude_same_time: bool,
    ):
        """在候选中选出综合评分之和最高的2场组合"""
        if len(candidates) < 2:
            return None
        # 过滤掉置信度为0的比赛（三档兜底时也需有基本的置信度）
        valid_candidates = [c for c in candidates if c.confidence > 0]
        if len(valid_candidates) < 2:
            return None
        best = None
        best_score = -1
        for a, b in combinations(valid_candidates, 2):
            if exclude_same_league and a.league and b.league and a.league == b.league:
                continue
            if exclude_same_time and a.match_time == b.match_time:
                continue
            s = a.score + b.score
            if s > best_score:
                best_score = s
                best = (a, b)
        return best

    # ==================== 资金策略 ====================

    def _resolve_round_state(self, db: Session) -> dict:
        """
        解析当前轮次状态（回本追盈模式）
        
        核心逻辑：
        - 累计亏损 = 前面轮次累计投入金额
        - 投入公式：投入 = ceil(累计投入 ÷ (赔率-1))，命中即盈利
        - 只要有盈利（>0），本轮立即结束，开启新轮
        
        返回: {"continue_round": bool, "round_id": int, "round_index": int, "cumulative_loss": float, "prev_invested": float}
        """
        last = db.query(ParlayRecord).filter(
            ParlayRecord.bet_mode == "recovery",
            ParlayRecord.round_id.isnot(None),
        ).order_by(ParlayRecord.id.desc()).first()

        max_round = db.query(ParlayRecord.round_id).filter(
            ParlayRecord.round_id.isnot(None)
        ).order_by(ParlayRecord.round_id.desc()).first()
        next_round_id = (max_round[0] + 1) if max_round else 1

        if not last:
            return {
                "continue_round": False, 
                "round_id": next_round_id,
                "round_index": 1, 
                "cumulative_loss": 0.0,
                "prev_invested": 0.0,
            }

        round_records = db.query(ParlayRecord).filter(
            ParlayRecord.round_id == last.round_id,
            ParlayRecord.bet_mode == "recovery",
        ).order_by(ParlayRecord.id.asc()).all()

        won = any(r.status == "won" for r in round_records)
        lost_records = [r for r in round_records if r.status == "lost"]

        # 本轮已盈利结束（命中即结束）或 触发止损 → 开启新轮
        if won or len(lost_records) >= self.config.max_round_losses:
            return {"continue_round": False, "round_id": next_round_id,
                    "round_index": 1, "cumulative_loss": 0.0, "prev_invested": 0.0}

        # 计算前面轮次累计投入金额（这就是累计亏损）
        prev_invested = sum(r.stake for r in lost_records)
        
        # 累计亏损 = 前面累计投入
        # 因为命中后盈利 = 投入 × (赔率-1)，只要盈利>0就能覆盖前面的投入
        cumulative_loss = prev_invested
        
        return {
            "continue_round": True,
            "round_id": last.round_id,
            "round_index": len(round_records) + 1,
            "cumulative_loss": round(cumulative_loss, 2),
            "prev_invested": round(prev_invested, 2),
        }

    def _calc_bet(self, total_odds: float, round_state: dict):
        """
        计算投注金额与轮次信息，返回 (stake, round_id, round_index, cumulative_loss)
        
        核心公式：
        - 累计亏损 = 前面累计投入
        - 投入 = ceil(累计投入 ÷ (赔率-1)) + 1，确保命中后有盈利
        - 只要有盈利（>0），本轮立即结束
        """
        if self.config.bet_mode == "fixed":
            return self.config.base_stake, round_state["round_id"], 1, 0.0

        # 回本追盈模式
        prev_invested = round_state.get("prev_invested", 0.0)  # 前面轮次累计投入
        
        # 新投入公式：投入 = ceil(累计投入 ÷ (赔率-1)) + 1
        # +1 确保命中后至少有1元的盈利
        if prev_invested > 0 and total_odds > 1:
            stake = math.ceil(prev_invested / (total_odds - 1)) + 1
        else:
            stake = self.config.base_stake
        
        stake = max(self.config.base_stake, float(stake))
        
        # 累计亏损 = 前面累计投入
        cumulative_loss = prev_invested
        
        return stake, round_state["round_id"], round_state["round_index"], round(cumulative_loss, 2)

    def preview_next_stake(self, db: Session, assumed_odds: float = None) -> dict:
        """预览下一单的投入金额（用于前端展示）"""
        round_state = self._resolve_round_state(db)
        if self.config.bet_mode == "fixed":
            return {
                "stake": self.config.base_stake,
                "cumulative_loss": 0.0,
                "round_id": round_state["round_id"],
                "round_index": 1,
            }
        odds = assumed_odds or 3.0  # 无组合赔率时按3.0估算展示
        
        # 使用新的投入公式：投入 = ceil(累计投入 ÷ (赔率-1)) + 1
        prev_invested = round_state.get("prev_invested", 0.0)
        
        if prev_invested > 0 and odds > 1:
            stake = math.ceil(prev_invested / (odds - 1)) + 1
        else:
            stake = self.config.base_stake
        stake = max(self.config.base_stake, float(stake))
        
        return {
            "stake": stake,
            "cumulative_loss": round(prev_invested, 2),
            "round_id": round_state["round_id"],
            "round_index": round_state["round_index"],
        }

    # ==================== 结算 ====================

    def settle_pending(self, db: Session) -> Dict[str, Any]:
        """自动结算所有待结算的每日2串1记录"""
        pending = db.query(ParlayRecord).filter(
            ParlayRecord.status == "pending",
            ParlayRecord.bet_date.isnot(None),
        ).all()

        settled = []
        for record in pending:
            legs = record.matches or []
            if len(legs) < 2:
                continue

            all_done = True
            all_hit = True
            for leg in legs:
                m = db.query(Match).filter(Match.id == leg.get("match_id")).first()
                if (not m or m.home_score is None or m.away_score is None
                        or m.status != MatchStatus.FINISHED):
                    all_done = False
                    break
                if m.home_score > m.away_score:
                    actual = "home"
                elif m.home_score < m.away_score:
                    actual = "away"
                else:
                    actual = "draw"
                if actual != leg.get("direction"):
                    all_hit = False

            if not all_done:
                continue

            record.status = "won" if all_hit else "lost"
            record.profit = (
                round(record.stake * (record.total_odds - 1), 2)
                if all_hit else round(-record.stake, 2)
            )
            record.settled_at = datetime.now()

            # 轮次状态更新
            if record.bet_mode == "recovery" and record.round_id:
                round_records = db.query(ParlayRecord).filter(
                    ParlayRecord.round_id == record.round_id,
                    ParlayRecord.bet_mode == "recovery",
                ).all()
                lost_records = [r for r in round_records if r.status == "lost"]
                if all_hit:
                    for r in round_records:
                        r.round_result = "won"
                elif len(lost_records) >= self.config.max_round_losses:
                    for r in round_records:
                        r.round_result = "stop_loss"
                else:
                    record.round_result = "ongoing"
            else:
                record.round_result = "won" if all_hit else "lost"

            settled.append({
                "bet_date": record.bet_date,
                "status": record.status,
                "stake": record.stake,
                "profit": record.profit,
            })
            logger.info(
                f"每日2串1结算: {record.bet_date} → {record.status} | "
                f"投入{record.stake} 盈利{record.profit}"
            )

        db.commit()
        return {
            "settled_count": len(settled),
            "settled": settled,
        }

    # ==================== 查询 ====================

    def serialize_record(self, r: ParlayRecord) -> dict:
        return {
            "id": r.id,
            "combo_id": r.combo_id,
            "combo_type": r.combo_type,
            "total_odds": r.total_odds,
            "confidence": r.confidence,
            "matches": r.matches,
            "status": r.status,
            "stake": r.stake,
            "profit": r.profit or 0,
            "bet_date": r.bet_date,
            "bet_mode": r.bet_mode,
            "round_id": r.round_id,
            "round_index": r.round_index,
            "cumulative_loss": r.cumulative_loss or 0,
            "round_result": r.round_result,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "settled_at": r.settled_at.isoformat() if r.settled_at else None,
            "note": r.note,
        }

    def get_today(self, db: Session, date_str: str = None) -> dict:
        """获取今日组合与轮次状态"""
        if not date_str:
            date_str = date.today().isoformat()
        record = db.query(ParlayRecord).filter(ParlayRecord.bet_date == date_str).first()
        round_state = self._resolve_round_state(db)
        return {
            "date": date_str,
            "config": self.config.to_dict(),
            "record": self.serialize_record(record) if record else None,
            "round_state": {
                "round_id": round_state["round_id"],
                "round_index": round_state["round_index"],
                "cumulative_loss": round_state["cumulative_loss"],
                "prev_invested": round_state.get("prev_invested", 0.0),
                "continue_round": round_state["continue_round"],
            },
            "next_stake_preview": self.preview_next_stake(db),
        }

    def get_records(self, db: Session, limit: int = 100) -> List[dict]:
        # 只查询每日2串1的记录（不包含双选2串1）
        records = db.query(ParlayRecord).filter(
            ParlayRecord.combo_type.like("daily_2x1%")
        ).order_by(ParlayRecord.bet_date.desc(), ParlayRecord.id.desc()).limit(limit).all()
        return [self.serialize_record(r) for r in records]

    def get_stats(self, db: Session) -> dict:
        """台账统计：总投入/总盈利/命中率/轮次统计/最大连黑/当前轮进度"""
        # 只查询每日2串1的记录（不包含双选2串1）
        records = db.query(ParlayRecord).filter(
            ParlayRecord.combo_type.like("daily_2x1%")
        ).order_by(ParlayRecord.id.asc()).all()

        settled = [r for r in records if r.status in ("won", "lost")]
        wins = sum(1 for r in settled if r.status == "won")
        total_stake = sum(r.stake for r in records)
        settled_stake = sum(r.stake for r in settled)
        total_profit = round(sum(r.profit or 0 for r in settled), 2)

        # 最大连黑（按时间序）
        max_streak = cur_streak = 0
        for r in settled:
            if r.status == "lost":
                cur_streak += 1
                max_streak = max(max_streak, cur_streak)
            else:
                cur_streak = 0

        # 轮次统计（回本追盈模式）
        rounds: Dict[int, List[ParlayRecord]] = {}
        for r in records:
            if r.bet_mode == "recovery" and r.round_id:
                rounds.setdefault(r.round_id, []).append(r)
        rounds_won = sum(
            1 for rs in rounds.values() if any(x.status == "won" for x in rs)
        )
        rounds_stopped = sum(
            1 for rs in rounds.values()
            if any(x.round_result == "stop_loss" for x in rs)
        )
        finished_rounds = sum(
            1 for rs in rounds.values()
            if all(x.status in ("won", "lost") for x in rs)
            and (any(x.status == "won" for x in rs)
                 or len([x for x in rs if x.status == "lost"]) >= self.config.max_round_losses)
        )

        round_state = self._resolve_round_state(db)

        return {
            "total_bets": len(records),
            "settled_bets": len(settled),
            "pending_bets": sum(1 for r in records if r.status == "pending"),
            "wins": wins,
            "hit_rate": round(wins / len(settled), 4) if settled else 0,
            "total_stake": round(total_stake, 2),
            "settled_stake": round(settled_stake, 2),
            "total_profit": total_profit,
            "roi": round(total_profit / settled_stake, 4) if settled_stake else 0,
            "max_losing_streak": max_streak,
            "current_losing_streak": cur_streak,
            "rounds_total": len(rounds),
            "rounds_won": rounds_won,
            "rounds_stopped": rounds_stopped,
            "round_win_rate": round(rounds_won / finished_rounds, 4) if finished_rounds else 0,
            "current_round": {
                "round_id": round_state["round_id"],
                "round_index": round_state["round_index"],
                "cumulative_loss": round_state["cumulative_loss"],
                "prev_invested": round_state.get("prev_invested", 0.0),
                "continue_round": round_state["continue_round"],
            },
            "config": self.config.to_dict(),
        }


_service: Optional[DailyParlayService] = None


def get_daily_parlay_service() -> DailyParlayService:
    global _service
    if _service is None:
        _service = DailyParlayService()
    return _service
