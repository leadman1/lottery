"""
高赔双选发现系统
================
发现赔率>1.8且EV>0.05的双选组合，用于4串1系统的前置验证

核心概念:
- 双选: 从胜、平、负中选择2个方向
- 双选赔率: 基于模型概率归一化计算: Odds = 1/(p1+p2)
- 高赔双选: 双选赔率 > 1.8
- 双选EV: (p1+p2) * Odds - 1
"""

import logging
from dataclasses import dataclass, asdict
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional, Tuple
from itertools import combinations

from sqlalchemy.orm import Session, joinedload

from app.models.team import Team, Match, MatchStatus
from app.models.odds import Odds
from app.models.prediction import Prediction

logger = logging.getLogger(__name__)

# 方向映射
DIRECTION_CN = {"home": "主胜", "draw": "平局", "away": "客胜"}
DIRECTION_ODDS_FIELD = {"home": "home_win", "draw": "draw", "away": "away_win"}
DIRECTION_PROB_FIELD = {"home": "prob_home", "draw": "prob_draw", "away": "prob_away"}


@dataclass
class DoubleOption:
    """双选组合"""
    direction1: str           # 方向1: home/draw/away
    direction2: str           # 方向2
    prob_sum: float           # 概率和 = p1 + p2
    double_odds: float        # 双选赔率
    ev: float                 # EV = prob_sum * double_odds - 1
    is_high_odds: bool        # 是否高赔(>1.8)
    is_value: bool            # 是否有价值(EV>0.05)


@dataclass
class DoubleBetCandidate:
    """双选候选比赛"""
    match_id: int
    match_date: str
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
    
    # 所有双选组合
    double_options: List[DoubleOption]
    
    # 综合评分
    score: float
    
    # 最佳双选（赔率最高且EV为正）
    best_double: Optional[DoubleOption] = None


@dataclass
class BacktestRecord:
    """回测单条记录"""
    match_id: int
    match_date: str
    league: str
    home_team: str
    away_team: str
    
    # 双选信息
    direction1: str
    direction2: str
    prob_sum: float
    double_odds: float
    ev: float
    
    # 实际结果
    actual_result: str        # home/draw/away
    is_hit: bool              # 是否命中
    
    # 收益
    profit: float             # 命中则 +赔率-1，否则 -1


@dataclass
class OddsRangeStats:
    """赔率区间统计"""
    range_label: str          # "1.8-2.0", "2.0-2.5", etc.
    count: int
    hit_count: int
    hit_rate: float
    avg_odds: float
    avg_ev: float
    total_profit: float
    roi: float


@dataclass
class BacktestResult:
    """回测结果"""
    total_matches: int
    total_hits: int
    hit_rate: float
    avg_odds: float
    avg_ev: float
    total_profit: float
    roi: float
    
    by_odds_range: List[OddsRangeStats]
    by_league: Dict[str, OddsRangeStats]


class ValueDoubleService:
    """高赔双选发现服务"""
    
    # 赔率区间定义
    ODDS_RANGES = [
        ("1.8-2.0", 1.8, 2.0),
        ("2.0-2.5", 2.0, 2.5),
        ("2.5-3.0", 2.5, 3.0),
        ("3.0+", 3.0, float('inf')),
    ]
    
    # 最小赔率和EV门槛
    MIN_ODDS = 1.8
    MIN_EV = 0.05
    
    def _calculate_double_options(self, prob_home: float, prob_draw: float, prob_away: float,
                                   odds_home: float, odds_draw: float, odds_away: float) -> List[DoubleOption]:
        """计算某场比赛的所有双选组合"""
        options = []
        
        # 三种双选组合
        combos = [
            ('home', 'draw', prob_home, prob_draw, odds_home, odds_draw),
            ('home', 'away', prob_home, prob_away, odds_home, odds_away),
            ('draw', 'away', prob_draw, prob_away, odds_draw, odds_away),
        ]
        
        for d1, d2, p1, p2, o1, o2 in combos:
            # 基于模型概率归一化计算双选赔率
            prob_sum = p1 + p2
            if prob_sum <= 0:
                continue
                
            double_odds = round(1.0 / prob_sum, 3)
            
            # 计算EV
            ev = round(prob_sum * double_odds - 1, 4)
            
            options.append(DoubleOption(
                direction1=d1,
                direction2=d2,
                prob_sum=round(prob_sum, 4),
                double_odds=double_odds,
                ev=ev,
                is_high_odds=double_odds > self.MIN_ODDS,
                is_value=ev > self.MIN_EV
            ))
        
        return options
    
    def _determine_outcome(self, match: Match) -> str:
        """判断比赛实际结果"""
        if match.home_score is None or match.away_score is None:
            return "unknown"
        if match.home_score > match.away_score:
            return "home"
        elif match.home_score < match.away_score:
            return "away"
        else:
            return "draw"
    
    def _check_double_hit(self, actual: str, d1: str, d2: str) -> bool:
        """判断双选是否命中（任一方向对即中）"""
        return actual == d1 or actual == d2
    
    def _get_odds_range(self, odds: float) -> str:
        """获取赔率区间标签"""
        for label, low, high in self.ODDS_RANGES:
            if low <= odds < high:
                return label
        return "其他"
    
    def _get_prob(self, candidate: DoubleBetCandidate, direction: str) -> float:
        """获取某方向概率"""
        return getattr(candidate, f'prob_{direction}', 0)
    
    def _get_odds(self, candidate: DoubleBetCandidate, direction: str) -> float:
        """获取某方向赔率"""
        return getattr(candidate, f'odds_{direction}', 0)
    
    def _get_current_period(self, db: Session) -> str:
        """获取今天对应的期次（基于竞彩期次规则：YYMMDD）"""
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
    
    def collect_candidates(self, db: Session, date_str: str = None) -> List[DoubleBetCandidate]:
        """收集今天期次下有预测记录的所有候选比赛"""
        # 获取今天期次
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
        
        # 获取当天所有预测记录（按 match_id 分组，取最新一条）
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
        
        candidates = []
        for m in matches:
            # 获取预测（使用预测映射）
            pred = pred_map.get(m.id)
            if not pred:
                continue
            
            # 获取赔率
            odds_rec = db.query(Odds).filter(Odds.match_id == m.id).first()
            if not odds_rec:
                continue
            
            p_home = pred.home_win_prob or 0
            p_draw = pred.draw_prob or 0
            p_away = pred.away_win_prob or 0
            
            o_home = odds_rec.home_win or 0
            o_draw = odds_rec.draw or 0
            o_away = odds_rec.away_win or 0
            
            # 跳过无效赔率
            if o_home <= 1.0 or o_draw <= 1.0 or o_away <= 1.0:
                continue
            
            # 计算所有双选组合
            double_options = self._calculate_double_options(
                p_home, p_draw, p_away,
                o_home, o_draw, o_away
            )
            
            # 找最佳双选（优先选高赔且有价值的，否则只选高赔的）
            high_odds_options = [o for o in double_options if o.is_high_odds]
            best_double = None
            if high_odds_options:
                # 优先选有价值且赔率最高的
                value_options = [o for o in high_odds_options if o.is_value]
                if value_options:
                    best_double = max(value_options, key=lambda x: x.double_odds)
                else:
                    best_double = max(high_odds_options, key=lambda x: x.double_odds)
            
            # 计算综合评分（方向概率 * 置信度）
            probs = {"home": p_home, "draw": p_draw, "away": p_away}
            best_dir = max(probs, key=probs.get)
            confidence = pred.confidence or 0
            score = round(probs[best_dir] * confidence, 4)
            
            candidates.append(DoubleBetCandidate(
                match_id=m.id,
                match_date=date_str,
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
                score=score,
                best_double=best_double
            ))
        
        return candidates
    
    def get_today_report(self, db: Session) -> Dict[str, Any]:
        """获取今日高赔双选报告"""
        candidates = self.collect_candidates(db)
        
        # 筛选高赔双选
        high_odds = []
        for c in candidates:
            if c.best_double:
                high_odds.append({
                    "candidate": c,
                    "best_double": c.best_double
                })
        
        # 统计
        if high_odds:
            avg_odds = sum(h["best_double"].double_odds for h in high_odds) / len(high_odds)
            avg_ev = sum(h["best_double"].ev for h in high_odds) / len(high_odds)
        else:
            avg_odds = 0
            avg_ev = 0
        
        return {
            "date": date.today().isoformat(),
            "total_candidates": len(candidates),
            "high_odds_count": len(high_odds),
            "avg_odds": round(avg_odds, 3),
            "avg_ev": round(avg_ev * 100, 2),  # 转为百分比
            "high_odds_list": [
                {
                    "match_id": h["candidate"].match_id,
                    "league": h["candidate"].league,
                    "home_team": h["candidate"].home_team,
                    "away_team": h["candidate"].away_team,
                    "match_time": h["candidate"].match_time,
                    "prob_sum": h["best_double"].prob_sum,
                    "double_odds": h["best_double"].double_odds,
                    "ev": round(h["best_double"].ev * 100, 2),
                    "direction1": DIRECTION_CN.get(h["best_double"].direction1, h["best_double"].direction1),
                    "direction2": DIRECTION_CN.get(h["best_double"].direction2, h["best_double"].direction2),
                }
                for h in high_odds
            ]
        }
    
    def get_candidates_detail(self, db: Session, date_str: str = None) -> Dict[str, Any]:
        """获取候选列表详情（包含所有双选计算过程）"""
        candidates = self.collect_candidates(db, date_str)
        
        result = []
        for c in candidates:
            item = {
                "match_id": c.match_id,
                "league": c.league,
                "home_team": c.home_team,
                "away_team": c.away_team,
                "match_time": c.match_time,
                "prob_home": c.prob_home,
                "prob_draw": c.prob_draw,
                "prob_away": c.prob_away,
                "odds_home": c.odds_home,
                "odds_draw": c.odds_draw,
                "odds_away": c.odds_away,
                "confidence": c.confidence,
                "score": c.score,
                "double_options": [
                    {
                        "directions": f"{DIRECTION_CN.get(o.direction1, o.direction1)}+{DIRECTION_CN.get(o.direction2, o.direction2)}",
                        "prob_sum": o.prob_sum,
                        "double_odds": o.double_odds,
                        "ev": round(o.ev * 100, 2),
                        "is_high_odds": o.is_high_odds,
                        "is_value": o.is_value,
                    }
                    for o in c.double_options
                ],
                "best_double": None
            }
            
            if c.best_double:
                item["best_double"] = {
                    "directions": f"{DIRECTION_CN.get(c.best_double.direction1, c.best_double.direction1)}+{DIRECTION_CN.get(c.best_double.direction2, c.best_double.direction2)}",
                    "prob_sum": c.best_double.prob_sum,
                    "double_odds": c.best_double.double_odds,
                    "ev": round(c.best_double.ev * 100, 2),
                }
            
            result.append(item)
        
        # 按score降序排序
        result.sort(key=lambda x: x["score"], reverse=True)
        
        return {
            "date": date_str or date.today().isoformat(),
            "count": len(result),
            "candidates": result
        }
    
    def backtest(
        self,
        db: Session,
        start_date: str,
        end_date: str,
        min_odds: float = 1.8,
        min_ev: float = 0.0
    ) -> Dict[str, Any]:
        """回测指定日期范围的高赔双选"""
        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
        
        records = []
        
        # 遍历日期范围内每一天
        current = start
        while current <= end:
            date_str = current.isoformat()
            candidates = self.collect_candidates(db, date_str)
            
            for c in candidates:
                for option in c.double_options:
                    # 筛选条件
                    if option.double_odds < min_odds:
                        continue
                    if option.ev < min_ev:
                        continue
                    
                    # 查询实际赛果
                    match = db.query(Match).filter(Match.id == c.match_id).first()
                    if not match or match.status != MatchStatus.FINISHED:
                        continue
                    if match.home_score is None or match.away_score is None:
                        continue
                    
                    actual = self._determine_outcome(match)
                    is_hit = self._check_double_hit(actual, option.direction1, option.direction2)
                    profit = option.double_odds - 1 if is_hit else -1
                    
                    records.append(BacktestRecord(
                        match_id=c.match_id,
                        match_date=date_str,
                        league=c.league,
                        home_team=c.home_team,
                        away_team=c.away_team,
                        direction1=option.direction1,
                        direction2=option.direction2,
                        prob_sum=option.prob_sum,
                        double_odds=option.double_odds,
                        ev=option.ev,
                        actual_result=actual,
                        is_hit=is_hit,
                        profit=profit
                    ))
            
            current += timedelta(days=1)
        
        return self._compile_backtest_result(records)
    
    def backtest_by_league(
        self,
        db: Session,
        start_date: str,
        end_date: str,
        min_odds: float = 1.8,
        min_ev: float = 0.0
    ) -> Dict[str, Any]:
        """按联赛回测分析"""
        # 获取所有记录（复用backtest的计算逻辑）
        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
        
        records = []
        current = start
        while current <= end:
            date_str = current.isoformat()
            candidates = self.collect_candidates(db, date_str)
            
            for c in candidates:
                for option in c.double_options:
                    if option.double_odds < min_odds or option.ev < min_ev:
                        continue
                    
                    match = db.query(Match).filter(Match.id == c.match_id).first()
                    if not match or match.status != MatchStatus.FINISHED:
                        continue
                    if match.home_score is None or match.away_score is None:
                        continue
                    
                    actual = self._determine_outcome(match)
                    is_hit = self._check_double_hit(actual, option.direction1, option.direction2)
                    profit = option.double_odds - 1 if is_hit else -1
                    
                    records.append(BacktestRecord(
                        match_id=c.match_id,
                        match_date=date_str,
                        league=c.league,
                        home_team=c.home_team,
                        away_team=c.away_team,
                        direction1=option.direction1,
                        direction2=option.direction2,
                        prob_sum=option.prob_sum,
                        double_odds=option.double_odds,
                        ev=option.ev,
                        actual_result=actual,
                        is_hit=is_hit,
                        profit=profit
                    ))
            
            current += timedelta(days=1)
        
        # 编译整体结果
        result = self._compile_backtest_result(records)
        
        # 按联赛分组
        league_records: Dict[str, List[BacktestRecord]] = {}
        for r in records:
            league_records.setdefault(r.league, []).append(r)
        
        league_stats = {}
        for league, recs in league_records.items():
            stats = self._calc_stats(recs)
            league_stats[league] = {
                "league": league,
                "count": stats["count"],
                "hit_rate": round(stats["hit_rate"] * 100, 2),
                "avg_odds": round(stats["avg_odds"], 3),
                "avg_ev": round(stats["avg_ev"] * 100, 2),
                "roi": round(stats["roi"] * 100, 2),
            }
        
        return {
            "summary": result,
            "by_league": league_stats
        }
    
    def _get_all_records(
        self,
        db: Session,
        start_date: str,
        end_date: str,
        min_odds: float,
        min_ev: float
    ) -> List[BacktestRecord]:
        """获取所有回测记录"""
        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
        
        records = []
        current = start
        while current <= end:
            date_str = current.isoformat()
            candidates = self.collect_candidates(db, date_str)
            
            for c in candidates:
                for option in c.double_options:
                    if option.double_odds < min_odds or option.ev < min_ev:
                        continue
                    
                    match = db.query(Match).filter(Match.id == c.match_id).first()
                    if not match or match.status != MatchStatus.FINISHED:
                        continue
                    if match.home_score is None or match.away_score is None:
                        continue
                    
                    actual = self._determine_outcome(match)
                    is_hit = self._check_double_hit(actual, option.direction1, option.direction2)
                    profit = option.double_odds - 1 if is_hit else -1
                    
                    records.append(BacktestRecord(
                        match_id=c.match_id,
                        match_date=date_str,
                        league=c.league,
                        home_team=c.home_team,
                        away_team=c.away_team,
                        direction1=option.direction1,
                        direction2=option.direction2,
                        prob_sum=option.prob_sum,
                        double_odds=option.double_odds,
                        ev=option.ev,
                        actual_result=actual,
                        is_hit=is_hit,
                        profit=profit
                    ))
            
            current += timedelta(days=1)
        
        return records
    
    def _compile_backtest_result(self, records: List[BacktestRecord]) -> Dict[str, Any]:
        """编译回测结果"""
        if not records:
            return {
                "total_matches": 0,
                "total_hits": 0,
                "hit_rate": 0,
                "avg_odds": 0,
                "avg_ev": 0,
                "total_profit": 0,
                "roi": 0,
                "by_odds_range": [],
                "records": []
            }
        
        # 整体统计
        total = len(records)
        hits = sum(1 for r in records if r.is_hit)
        total_profit = sum(r.profit for r in records)
        
        # 按赔率区间分组
        range_records: Dict[str, List[BacktestRecord]] = {}
        for r in records:
            label = self._get_odds_range(r.double_odds)
            range_records.setdefault(label, []).append(r)
        
        by_range = []
        for label, _, _ in self.ODDS_RANGES:
            if label in range_records:
                recs = range_records[label]
                stats = self._calc_stats(recs)
                by_range.append(OddsRangeStats(
                    range_label=label,
                    count=stats["count"],
                    hit_count=stats["hits"],
                    hit_rate=stats["hit_rate"],
                    avg_odds=stats["avg_odds"],
                    avg_ev=stats["avg_ev"],
                    total_profit=stats["total_profit"],
                    roi=stats["roi"]
                ))
        
        return {
            "total_matches": total,
            "total_hits": hits,
            "hit_rate": round(hits / total * 100, 2) if total > 0 else 0,
            "avg_odds": round(sum(r.double_odds for r in records) / total, 3),
            "avg_ev": round(sum(r.ev for r in records) / total * 100, 2),
            "total_profit": round(total_profit, 4),
            "roi": round(total_profit / total * 100, 2),
            "by_odds_range": [
                {
                    "range": s.range_label,
                    "count": s.count,
                    "hit_count": s.hit_count,
                    "hit_rate": round(s.hit_rate * 100, 2),
                    "avg_odds": round(s.avg_odds, 3),
                    "avg_ev": round(s.avg_ev * 100, 2),
                    "total_profit": round(s.total_profit, 4),
                    "roi": round(s.roi * 100, 2),
                }
                for s in by_range
            ],
            "records": [
                {
                    "match_date": r.match_date,
                    "league": r.league,
                    "home_team": r.home_team,
                    "away_team": r.away_team,
                    "directions": f"{DIRECTION_CN.get(r.direction1, r.direction1)}+{DIRECTION_CN.get(r.direction2, r.direction2)}",
                    "double_odds": r.double_odds,
                    "ev": round(r.ev * 100, 2),
                    "actual_result": DIRECTION_CN.get(r.actual_result, r.actual_result),
                    "is_hit": r.is_hit,
                    "profit": round(r.profit, 4),
                }
                for r in records[:100]  # 最多返回100条详情
            ]
        }
    
    def _calc_stats(self, records: List[BacktestRecord]) -> Dict[str, Any]:
        """计算统计指标"""
        if not records:
            return {"count": 0, "hits": 0, "hit_rate": 0, "avg_odds": 0, "avg_ev": 0, "total_profit": 0, "roi": 0}
        
        total = len(records)
        hits = sum(1 for r in records if r.is_hit)
        total_profit = sum(r.profit for r in records)
        
        return {
            "count": total,
            "hits": hits,
            "hit_rate": hits / total,
            "avg_odds": sum(r.double_odds for r in records) / total,
            "avg_ev": sum(r.ev for r in records) / total,
            "total_profit": total_profit,
            "roi": total_profit / total
        }
    
    def find_optimal_threshold(
        self,
        db: Session,
        start_date: str,
        end_date: str
    ) -> Dict[str, Any]:
        """寻找最优赔率/EV门槛"""
        # 测试不同赔率门槛
        odds_thresholds = [1.6, 1.7, 1.8, 1.9, 2.0, 2.2, 2.5]
        ev_thresholds = [0.0, 0.03, 0.05, 0.08, 0.10]
        
        results = []
        for min_odds in odds_thresholds:
            for min_ev in ev_thresholds:
                records = self._get_all_records(db, start_date, end_date, min_odds, min_ev)
                if len(records) < 20:  # 样本太少跳过
                    continue
                
                stats = self._calc_stats(records)
                results.append({
                    "min_odds": min_odds,
                    "min_ev": min_ev,
                    "count": stats["count"],
                    "hit_rate": round(stats["hit_rate"] * 100, 2),
                    "avg_odds": round(stats["avg_odds"], 3),
                    "avg_ev": round(stats["avg_ev"] * 100, 2),
                    "roi": round(stats["roi"] * 100, 2),
                    "total_profit": round(stats["total_profit"], 4),
                })
        
        # 找出ROI最高的组合
        if results:
            best = max(results, key=lambda x: x["roi"])
        else:
            best = None
        
        return {
            "all_results": results,
            "best_threshold": best,
            "date_range": f"{start_date} ~ {end_date}"
        }


# 单例
_service: Optional[ValueDoubleService] = None


def get_value_double_service() -> ValueDoubleService:
    global _service
    if _service is None:
        _service = ValueDoubleService()
    return _service
