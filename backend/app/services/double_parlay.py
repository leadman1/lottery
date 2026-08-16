# -*- coding: utf-8 -*-
"""
双选2串1服务
基于高赔双选发现的自动2串1投注
"""
import os
import json
import math
import logging
from dataclasses import dataclass, asdict
from datetime import datetime, date, timedelta
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session, joinedload

from app.models.team import Team, Match, MatchStatus
from app.models.odds import Odds
from app.models.prediction import Prediction
from app.models.parlay_record import ParlayRecord

logger = logging.getLogger(__name__)

# 配置文件路径
CONFIG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "config")
CONFIG_PATH = os.path.join(CONFIG_DIR, "double_parlay_config.json")

# 方向映射
DIRECTION_CN = {"home": "主胜", "draw": "平局", "away": "客胜"}
DIRECTION_ODDS_FIELD = {"home": "home_win", "draw": "draw", "away": "away_win"}


@dataclass
class DoubleOption:
    """双选组合"""
    direction1: str
    direction2: str
    prob_sum: float
    double_odds: float
    ev: float
    is_high_odds: bool
    is_value: bool


@dataclass 
class DoubleBetMatch:
    """双选2串1单场比赛"""
    match_id: int
    league: str
    home_team: str
    away_team: str
    match_time: str
    
    # 模型概率
    prob_home: float
    prob_draw: float
    prob_away: float
    
    # 庄家赔率
    odds_home: float
    odds_draw: float
    odds_away: float
    
    # 置信度
    confidence: float
    
    # 所有双选选项
    double_options: List[DoubleOption]
    
    # 最佳双选
    best_double: Optional[DoubleOption]
    
    # 是否推荐
    recommended: bool
    recommend_reason: str
    
    def __init__(self, match_id: int, league: str, home_team: str, away_team: str, 
                 match_time: str, prob_home: float, prob_draw: float, prob_away: float,
                 odds_home: float, odds_draw: float, odds_away: float, confidence: float,
                 double_options: List[DoubleOption] = None, best_double: Optional[DoubleOption] = None,
                 recommended: bool = False, recommend_reason: str = ""):
        self.match_id = match_id
        self.league = league
        self.home_team = home_team
        self.away_team = away_team
        self.match_time = match_time
        self.prob_home = prob_home
        self.prob_draw = prob_draw
        self.prob_away = prob_away
        self.odds_home = odds_home
        self.odds_draw = odds_draw
        self.odds_away = odds_away
        self.confidence = confidence
        self.double_options = double_options or []
        self.best_double = best_double
        self.recommended = recommended
        self.recommend_reason = recommend_reason


@dataclass
class DoubleParlayConfig:
    """双选2串1配置"""
    bet_mode: str = "fixed"          # fixed固定 / recovery回本追盈
    base_stake: float = 10.0         # 基础投注金额（元）
    target_profit: float = 1.0       # 回本追盈目标盈利（元）
    max_round_losses: int = 8        # 单轮最大连黑止损上限

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "DoubleParlayConfig":
        valid = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in data.items() if k in valid})


def _load_config() -> DoubleParlayConfig:
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                return DoubleParlayConfig.from_dict(json.load(f))
    except Exception as e:
        logger.warning(f"读取双选2串1配置失败: {e}")
    return DoubleParlayConfig()


def _save_config(config: DoubleParlayConfig):
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(config.to_dict(), f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.warning(f"保存双选2串1配置失败: {e}")


class DoubleParlayService:
    """双选2串1服务"""
    
    MIN_ODDS = 1.8  # 最小赔率门槛
    
    def __init__(self):
        self.config = _load_config()
    
    # ==================== 配置 ====================
    
    def get_config(self) -> dict:
        return self.config.to_dict()
    
    def update_config(self, data: dict) -> dict:
        self.config = DoubleParlayConfig.from_dict({**self.config.to_dict(), **data})
        _save_config(self.config)
        return self.config.to_dict()
    
    # ==================== 辅助函数 ====================
    
    def _calculate_double_options(self, prob_home: float, prob_draw: float, prob_away: float,
                                   odds_home: float, odds_draw: float, odds_away: float) -> List[DoubleOption]:
        """计算某场比赛的所有双选组合"""
        options = []
        
        combos = [
            ('home', 'draw', prob_home, prob_draw, odds_home, odds_draw),
            ('home', 'away', prob_home, prob_away, odds_home, odds_away),
            ('draw', 'away', prob_draw, prob_away, odds_draw, odds_away),
        ]
        
        for d1, d2, p1, p2, o1, o2 in combos:
            prob_sum = p1 + p2
            if prob_sum <= 0 or not o1 or not o2:
                continue

            # 庄家双选实际可获得赔率（由两方向单方赔率推导）
            bookmaker_double_odds = 1.0 / (1.0 / o1 + 1.0 / o2)

            # 计算EV：模型命中概率 × 实际可获赔率 - 1（修复前用公允赔率 1/prob_sum，导致 EV 恒为 0）
            ev = round(prob_sum * bookmaker_double_odds - 1, 4)
            double_odds = round(bookmaker_double_odds, 3)
            
            options.append(DoubleOption(
                direction1=d1,
                direction2=d2,
                prob_sum=round(prob_sum, 4),
                double_odds=double_odds,
                ev=ev,
                is_high_odds=double_odds > self.MIN_ODDS,
                is_value=ev > 0.05
            ))
        
        return options
    
    def _get_current_period(self, db: Session) -> str:
        """获取今天对应的期次"""
        today = date.today()
        today_period = today.strftime('%y%m%d')
        
        match = db.query(Match).filter(
            Match.period == today_period,
            Match.status == MatchStatus.SCHEDULED,
        ).first()
        
        if match:
            return today_period
        
        # 查找包含今天日期的比赛的期次
        today_str = today.isoformat()
        match = db.query(Match).filter(
            Match.period.isnot(None),
            Match.period != "",
            Match.status == MatchStatus.SCHEDULED,
            Match.match_time >= today_str,
        ).order_by(Match.period.asc()).first()
        
        if match and match.period:
            return match.period
        
        # 兼容旧逻辑
        match = db.query(Match).filter(
            Match.period.isnot(None),
            Match.period != "",
            Match.status == MatchStatus.SCHEDULED,
        ).order_by(Match.period.desc()).first()
        
        if match and match.period:
            return match.period
        return None
    
    def collect_all_matches(self, db: Session) -> List[DoubleBetMatch]:
        """收集今天期次下所有比赛"""
        period = self._get_current_period(db)
        if not period:
            return []
        
        # 查询今天期次下所有比赛
        matches = db.query(Match).options(
            joinedload(Match.home_team),
            joinedload(Match.away_team)
        ).filter(
            Match.period == period,
            Match.status == MatchStatus.SCHEDULED,
        ).all()
        
        if not matches:
            return []
        
        # 获取当天所有预测记录
        today = date.today()
        today_start = datetime.combine(today, datetime.min.time())
        today_end = datetime.combine(today, datetime.max.time())
        
        all_predictions = db.query(Prediction).filter(
            Prediction.created_at >= today_start,
            Prediction.created_at <= today_end,
        ).all()
        
        # 建立预测映射
        pred_map = {}
        for p in all_predictions:
            if p.match_id not in pred_map or p.id > pred_map[p.match_id].id:
                pred_map[p.match_id] = p
        
        result = []
        for m in matches:
            pred = pred_map.get(m.id)
            
            odds_rec = db.query(Odds).filter(Odds.match_id == m.id).first()
            
            p_home = pred.home_win_prob if pred else 0
            p_draw = pred.draw_prob if pred else 0
            p_away = pred.away_win_prob if pred else 0
            
            o_home = odds_rec.home_win if odds_rec else 0
            o_draw = odds_rec.draw if odds_rec else 0
            o_away = odds_rec.away_win if odds_rec else 0
            
            # 计算双选组合
            double_options = self._calculate_double_options(
                p_home, p_draw, p_away,
                o_home, o_draw, o_away
            )
            
            # 找最佳双选（高赔的）
            high_odds_options = [o for o in double_options if o.is_high_odds]
            best_double = None
            recommended = False
            recommend_reason = ""
            
            if high_odds_options:
                # 优先选有价值且赔率最高的
                value_options = [o for o in high_odds_options if o.is_value]
                if value_options:
                    best_double = max(value_options, key=lambda x: x.double_odds)
                    recommended = True
                    recommend_reason = f"高赔有价值 {best_double.double_odds}倍 EV+{(best_double.ev*100):.1f}%"
                else:
                    best_double = max(high_odds_options, key=lambda x: x.double_odds)
                    recommended = True
                    recommend_reason = f"高赔 {best_double.double_odds}倍 EV{(best_double.ev*100):.1f}%"
            else:
                recommend_reason = "无高赔双选"
            
            confidence = pred.confidence if pred else 0
            
            result.append(DoubleBetMatch(
                match_id=m.id,
                league=m.league or "",
                home_team=m.home_team.name if m.home_team else "未知",
                away_team=m.away_team.name if m.away_team else "未知",
                match_time=m.match_time.strftime("%H:%M") if m.match_time else "",
                prob_home=round(p_home, 4),
                prob_draw=round(p_draw, 4),
                prob_away=round(p_away, 4),
                odds_home=o_home,
                odds_draw=o_draw,
                odds_away=o_away,
                confidence=round(confidence, 4),
                double_options=double_options,
                best_double=best_double,
                recommended=recommended,
                recommend_reason=recommend_reason
            ))
        
        return result
    
    def get_matches_with_recommendation(self, db: Session) -> Dict[str, Any]:
        """获取所有比赛，标记推荐状态"""
        matches = self.collect_all_matches(db)
        
        recommended = [m for m in matches if m.recommended]
        
        return {
            "period": self._get_current_period(db),
            "total_matches": len(matches),
            "recommended_count": len(recommended),
            "matches": [
                {
                    "match_id": m.match_id,
                    "league": m.league,
                    "home_team": m.home_team,
                    "away_team": m.away_team,
                    "match_time": m.match_time,
                    "prob_home": m.prob_home,
                    "prob_draw": m.prob_draw,
                    "prob_away": m.prob_away,
                    "odds_home": m.odds_home,
                    "odds_draw": m.odds_draw,
                    "odds_away": m.odds_away,
                    "confidence": m.confidence,
                    "recommended": m.recommended,
                    "recommend_reason": m.recommend_reason,
                    "best_double": {
                        "direction1": DIRECTION_CN.get(m.best_double.direction1, m.best_double.direction1) if m.best_double else None,
                        "direction2": DIRECTION_CN.get(m.best_double.direction2, m.best_double.direction2) if m.best_double else None,
                        "prob_sum": m.best_double.prob_sum if m.best_double else None,
                        "double_odds": m.best_double.double_odds if m.best_double else None,
                        "ev": round(m.best_double.ev * 100, 2) if m.best_double else None,
                    } if m.best_double else None,
                }
                for m in matches
            ]
        }
    
    # ==================== 投注计划生成 ====================
    
    def _resolve_round_state(self, db: Session) -> Dict[str, Any]:
        """解析当前轮次状态（回本追盈模式）"""
        today = date.today().isoformat()
        
        # 找今天的第一条记录作为round_id
        first_today = db.query(ParlayRecord).filter(
            ParlayRecord.bet_date == today,
            ParlayRecord.combo_type.like("double_2x1%")
        ).order_by(ParlayRecord.id.asc()).first()
        
        if first_today:
            return {
                "round_id": first_today.round_id,
                "prev_invested": 0.0,
            }
        
        # 找最近一轮的回本追盈记录
        last_round = db.query(ParlayRecord).filter(
            ParlayRecord.bet_mode == "recovery",
            ParlayRecord.combo_type.like("double_2x1%"),
        ).order_by(ParlayRecord.round_id.desc()).first()
        
        if last_round:
            # 计算该轮累计投入
            records = db.query(ParlayRecord).filter(
                ParlayRecord.round_id == last_round.round_id,
                ParlayRecord.bet_mode == "recovery",
                ParlayRecord.combo_type.like("double_2x1%"),
            ).all()
            prev_invested = sum(r.stake for r in records if r.status != "won")
            return {
                "round_id": last_round.round_id,
                "prev_invested": round(prev_invested, 2),
            }
        
        return {"round_id": 1, "prev_invested": 0.0}
    
    def _calc_bet(self, total_odds: float, round_state: Dict[str, Any]) -> tuple:
        """计算投注金额"""
        if self.config.bet_mode == "fixed":
            return self.config.base_stake, round_state.get("round_id", 1), 1, 0.0
        
        # 回本追盈模式
        round_id = round_state.get("round_id", 1)
        prev_invested = round_state.get("prev_invested", 0.0)
        
        # 投入 = ceil(累计投入 / (赔率-1)) + 1
        if total_odds > 1:
            stake = math.ceil(prev_invested / (total_odds - 1)) + 1
        else:
            stake = self.config.base_stake
        
        stake = max(stake, self.config.base_stake)  # 至少投入基础金额
        
        return stake, round_id, 1, round(prev_invested, 2)
    
    def _select_best_pair(self, matches: List[DoubleBetMatch]) -> tuple:
        """选择最佳双选组合（2场比赛）"""
        # 只选有高赔双选的
        recommended = [m for m in matches if m.recommended and m.best_double]
        if len(recommended) < 2:
            # 放宽条件，只要有best_double
            recommended = [m for m in matches if m.best_double]
        
        if len(recommended) < 2:
            return None, None, 0
        
        # 按综合评分排序（赔率 × 概率之和）
        def score(m: DoubleBetMatch) -> float:
            bd = m.best_double
            return bd.double_odds * bd.prob_sum if bd else 0
        
        recommended.sort(key=score, reverse=True)
        return recommended[0], recommended[1], 1
    
    def generate_double_parlay(self, db: Session, period: str = None) -> Dict[str, Any]:
        """
        生成双选2串1（幂等：该期次已生成则直接返回）
        """
        if not period:
            period = self._get_current_period(db)
        
        if not period:
            return {"generated": False, "message": "无法获取当前期次，请先采集今日数据"}
        
        # 幂等检查
        existing = db.query(ParlayRecord).filter(
            ParlayRecord.period == period,
            ParlayRecord.combo_type.like("double_2x1%"),
            ParlayRecord.period_index == 1
        ).first()
        if existing:
            return {"generated": False, "message": f"期次{period}已出单", "record": self._serialize_record(existing)}
        
        # 收集所有比赛
        matches = self.collect_all_matches(db)
        if len(matches) < 2:
            return {"generated": False, "message": f"期次{period}比赛不足2场", "matches_count": len(matches)}
        
        # 选择最佳组合
        match1, match2, tier = self._select_best_pair(matches)
        if not match1 or not match2:
            return {"generated": False, "message": "未能选出符合条件的双选组合"}
        
        # 计算组合赔率
        odds1 = match1.best_double.double_odds
        odds2 = match2.best_double.double_odds
        total_odds = round(odds1 * odds2, 3)
        prob_sum = round(match1.best_double.prob_sum * match2.best_double.prob_sum, 4)
        
        # 资金策略
        round_state = self._resolve_round_state(db)
        stake, round_id, round_index, cumulative_loss = self._calc_bet(total_odds, round_state)
        
        # 构建matches
        def make_double_match(m: DoubleBetMatch) -> dict:
            bd = m.best_double
            return {
                "match_id": m.match_id,
                "league": m.league,
                "home_team": m.home_team,
                "away_team": m.away_team,
                "match_time": m.match_time,
                "direction": f"{bd.direction1}+{bd.direction2}",
                "direction_cn": f"{DIRECTION_CN.get(bd.direction1, bd.direction1)}+{DIRECTION_CN.get(bd.direction2, bd.direction2)}",
                "odds": bd.double_odds,
                "prob": bd.prob_sum,
                "confidence": m.confidence,
            }
        
        record = ParlayRecord(
            combo_id=f"double_{period}",
            combo_type=f"double_2x1_tier{tier}",
            total_odds=total_odds,
            confidence=round(min(match1.confidence, match2.confidence), 4),
            matches=[make_double_match(match1), make_double_match(match2)],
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
            note=f"双选2串1自动投注（期次{period}，{self.config.bet_mode}模式）",
        )
        
        db.add(record)
        db.commit()
        db.refresh(record)
        
        logger.info(f"双选2串1已生成: 期次{period} | 赔率{total_odds} | 投入{stake}元")
        
        return {
            "generated": True,
            "tier": tier,
            "period": period,
            "record": self._serialize_record(record),
            "matches": self.get_matches_with_recommendation(db),
        }
    
    def _serialize_record(self, record: ParlayRecord) -> dict:
        """序列化记录"""
        return {
            "id": record.id,
            "combo_id": record.combo_id,
            "combo_type": record.combo_type,
            "total_odds": record.total_odds,
            "confidence": record.confidence,
            "matches": record.matches,
            "status": record.status,
            "stake": record.stake,
            "profit": record.profit,
            "bet_date": record.bet_date,
            "period": record.period,
            "note": record.note,
            "bet_mode": record.bet_mode,
            "round_id": record.round_id,
            "round_index": record.round_index,
            "round_result": record.round_result,
        }
    
    def get_records(self, db: Session, limit: int = 50, status: str = None) -> Dict[str, Any]:
        """获取双选2串1历史记录"""
        query = db.query(ParlayRecord).filter(
            ParlayRecord.combo_type.like("double_2x1%")
        ).order_by(ParlayRecord.id.desc())
        
        if status:
            query = query.filter(ParlayRecord.status == status)
        
        records = query.limit(limit).all()
        
        return {
            "total": len(records),
            "records": [self._serialize_record(r) for r in records],
        }
    
    def get_stats(self, db: Session) -> Dict[str, Any]:
        """获取双选2串1统计数据"""
        # 获取所有双选2串1记录
        records = db.query(ParlayRecord).filter(
            ParlayRecord.combo_type.like("double_2x1%")
        ).all()
        
        total = len(records)
        won = len([r for r in records if r.status == "won"])
        lost = len([r for r in records if r.status == "lost"])
        pending = len([r for r in records if r.status == "pending"])
        
        total_stake = sum(r.stake for r in records)
        total_profit = sum(r.profit for r in records)
        
        hit_rate = (won / total * 100) if total > 0 else 0
        roi = (total_profit / total_stake * 100) if total_stake > 0 else 0
        
        # 按轮次统计
        rounds = {}
        for r in records:
            if r.round_id:
                if r.round_id not in rounds:
                    rounds[r.round_id] = {"won": 0, "lost": 0, "ongoing": 0}
                if r.status == "won":
                    rounds[r.round_id]["won"] += 1
                elif r.status == "lost":
                    rounds[r.round_id]["lost"] += 1
                else:
                    rounds[r.round_id]["ongoing"] += 1
        
        return {
            "total": total,
            "won": won,
            "lost": lost,
            "pending": pending,
            "hit_rate": round(hit_rate, 2),
            "total_stake": round(total_stake, 2),
            "total_profit": round(total_profit, 2),
            "roi": round(roi, 2),
            "rounds": rounds,
        }


def get_double_parlay_service() -> DoubleParlayService:
    return DoubleParlayService()
