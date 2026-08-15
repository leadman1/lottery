"""
高赔双选发现系统 V2
================
基于正确EV公式的双选价值发现

核心概念:
- 单场EV = 模型概率 × 庄家赔率 - 1
- 正EV = 模型认为的概率 > 市场隐含概率
- 双选价值 = 两个方向的综合EV评估

3种策略:
- A(保守): 两个方向EV都为正
- B(进取): EV最高 + 任意次高方向
- C(门槛): EV>5%选单选, 0<EV<5%选双选
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional, Tuple
from enum import Enum

from sqlalchemy.orm import Session, joinedload

from app.models.team import Team, Match, MatchStatus
from app.models.odds import Odds
from app.models.prediction import Prediction

logger = logging.getLogger(__name__)

# 方向映射
DIRECTION_CN = {"home": "主胜", "draw": "平局", "away": "客胜"}
DIRECTION_ODDS_FIELD = {"home": "home_win", "draw": "draw", "away": "away_win"}


class StrategyType(Enum):
    """策略类型"""
    CONSERVATIVE = "A"  # 保守：两个方向EV都为正
    AGGRESSIVE = "B"    # 进取：最高EV + 任意次高
    THRESHOLD = "C"     # 门槛：按EV大小决定单选/双选


@dataclass
class DirectionEV:
    """单方向EV分析"""
    direction: str           # home/draw/away
    prob: float             # 模型概率
    odds: float            # 庄家赔率
    implied_prob: float     # 市场隐含概率 = 1/odds
    ev: float              # 单场EV = prob * odds - 1
    deviation: float       # 偏差 = prob - implied_prob (正值表示被低估)
    is_value: bool         # 是否正EV (ev > 0)
    is_high_value: bool    # 是否高EV (ev > 0.05)


@dataclass
class SingleOption:
    """单选组合"""
    direction: str
    prob: float
    odds: float
    ev: float
    is_high_value: bool


@dataclass
class DoubleOption:
    """双选组合"""
    direction1: str
    direction2: str
    
    # 方向信息
    prob1: float
    prob2: float
    odds1: float
    odds2: float
    ev1: float
    ev2: float
    
    # 综合指标
    prob_sum: float        # 概率和 = p1 + p2
    avg_ev: float          # 平均EV = (ev1 + ev2) / 2
    min_ev: float          # 最小EV = min(ev1, ev2)
    max_ev: float          # 最大EV = max(ev1, ev2)
    
    # 市场指标
    market_odds: float     # 市场双选赔率（理论值）
    fair_odds: float       # 公平赔率 = 1/(p1+p2)
    odds_ratio: float      # market_odds / fair_odds (>1表示高赔)
    
    # 评估
    both_value: bool       # 两个方向都是正EV
    best_direction: str    # 最佳单选方向
    
    @property
    def hit_probability(self) -> float:
        """双选理论命中率"""
        return self.prob_sum
    
    @property
    def expected_value(self) -> float:
        """双选期望值 = 命中率 × 赔率 - 1"""
        return self.hit_probability * self.market_odds - 1


@dataclass
class MatchAnalysis:
    """比赛分析完整结果"""
    match_id: int
    match_date: str
    league: str
    home_team: str
    away_team: str
    match_time: str
    
    # 基础数据
    prob_home: float
    prob_draw: float
    prob_away: float
    odds_home: float
    odds_draw: float
    odds_away: float
    confidence: float
    
    # 各方向EV分析
    direction_evs: List[DirectionEV]
    
    # 所有可能的单选
    single_options: List[SingleOption]
    
    # 所有可能的双选
    double_options: List[DoubleOption]
    
    # 策略推荐
    recommended_A: Optional[DoubleOption] = None  # 保守策略推荐
    recommended_B: Optional[DoubleOption] = None  # 进取策略推荐
    recommended_C: Optional[Any] = None           # 门槛策略推荐
    
    # 综合评分
    score: float = 0


@dataclass
class BacktestResult:
    """回测结果"""
    strategy: StrategyType
    total_bets: int
    total_hits: int
    hit_rate: float
    avg_odds: float
    avg_ev: float
    total_profit: float
    roi: float
    
    # 按赔率区间分组
    by_odds_range: Dict[str, Dict] = field(default_factory=dict)
    
    # 按联赛分组
    by_league: Dict[str, Dict] = field(default_factory=dict)
    
    # 明细
    records: List[Dict] = field(default_factory=list)


@dataclass
class CompareResult:
    """策略对比结果"""
    strategy_A: BacktestResult
    strategy_B: BacktestResult
    strategy_C: BacktestResult
    
    best_strategy: StrategyType
    best_roi: float


class ValueDoubleServiceV2:
    """高赔双选发现服务 V2"""
    
    # 赔率区间
    ODDS_RANGES = [
        ("1.8-2.0", 1.8, 2.0),
        ("2.0-2.5", 2.0, 2.5),
        ("2.5-3.0", 2.5, 3.0),
        ("3.0+", 3.0, float('inf')),
    ]
    
    # EV门槛
    HIGH_EV_THRESHOLD = 0.05  # 5%以上算高EV
    MIN_EV_THRESHOLD = 0.0     # 0%以上算正EV
    
    def _calculate_direction_ev(self, prob: float, odds: float) -> DirectionEV:
        """计算单方向的EV"""
        implied_prob = 1.0 / odds if odds > 0 else 0
        ev = prob * odds - 1
        deviation = prob - implied_prob
        
        return DirectionEV(
            direction="home" if prob == self._get_prob_field("home") else
                     "draw" if prob == self._get_prob_field("draw") else "away",
            prob=prob,
            odds=odds,
            implied_prob=implied_prob,
            ev=ev,
            deviation=deviation,
            is_value=ev > self.MIN_EV_THRESHOLD,
            is_high_value=ev > self.HIGH_EV_THRESHOLD
        )
    
    def _get_prob_field(self, direction: str) -> float:
        """获取概率字段名的映射（供内部使用）"""
        return 0  # 占位
    
    def _analyze_match(
        self,
        prob_home: float, prob_draw: float, prob_away: float,
        odds_home: float, odds_draw: float, odds_away: float,
        confidence: float
    ) -> Tuple[List[DirectionEV], List[SingleOption], List[DoubleOption]]:
        """分析一场比赛的EV"""
        
        # 1. 计算各方向EV
        direction_evs = [
            DirectionEV("home", prob_home, odds_home, 1/odds_home, 
                       prob_home * odds_home - 1, prob_home - 1/odds_home,
                       prob_home * odds_home - 1 > 0, prob_home * odds_home - 1 > 0.05),
            DirectionEV("draw", prob_draw, odds_draw, 1/odds_draw,
                       prob_draw * odds_draw - 1, prob_draw - 1/odds_draw,
                       prob_draw * odds_draw - 1 > 0, prob_draw * odds_draw - 1 > 0.05),
            DirectionEV("away", prob_away, odds_away, 1/odds_away,
                       prob_away * odds_away - 1, prob_away - 1/odds_away,
                       prob_away * odds_away - 1 > 0, prob_away * odds_away - 1 > 0.05),
        ]
        
        # 2. 单选选项
        single_options = [
            SingleOption(d.direction, d.prob, d.odds, d.ev, d.is_high_value)
            for d in direction_evs if d.odds > 1
        ]
        
        # 3. 双选组合
        double_options = []
        combos = [
            ("home", "draw", prob_home, prob_draw, odds_home, odds_draw),
            ("home", "away", prob_away, prob_away, odds_home, odds_away),
            ("draw", "away", prob_draw, prob_away, odds_draw, odds_away),
        ]
        
        ev_map = {d.direction: d for d in direction_evs}
        
        for d1, d2, p1, p2, o1, o2 in combos:
            if o1 <= 1 or o2 <= 1:
                continue
            
            ev1 = ev_map[d1].ev
            ev2 = ev_map[d2].ev
            
            prob_sum = p1 + p2
            fair_odds = 1.0 / prob_sum if prob_sum > 0 else 0
            
            # 双选赔率：公平赔率 = 1/(p1+p2)
            # 市场赔率通常略低于公平赔率（庄家抽水）
            # 用庄家单选赔率估算市场双选赔率
            # 简化：market_odds = fair_odds * 某个系数(0.9-0.95表示抽水)
            market_odds = fair_odds * 0.93  # 默认抽水7%
            
            option = DoubleOption(
                direction1=d1,
                direction2=d2,
                prob1=p1,
                prob2=p2,
                odds1=o1,
                odds2=o2,
                ev1=ev1,
                ev2=ev2,
                prob_sum=prob_sum,
                avg_ev=(ev1 + ev2) / 2,
                min_ev=min(ev1, ev2),
                max_ev=max(ev1, ev2),
                market_odds=market_odds,
                fair_odds=fair_odds,
                odds_ratio=market_odds / fair_odds if fair_odds > 0 else 0,
                both_value=ev1 > 0 and ev2 > 0,
                best_direction=d1 if ev1 > ev2 else d2
            )
            double_options.append(option)
        
        return direction_evs, single_options, double_options
    
    def _select_by_strategy_A(self, doubles: List[DoubleOption]) -> Optional[DoubleOption]:
        """策略A(保守): 两个方向EV都为正，且赔率>1.8"""
        valid = [d for d in doubles if d.both_value and d.market_odds > 1.8]
        if not valid:
            return None
        return max(valid, key=lambda x: x.market_odds)
    
    def _select_by_strategy_B(self, doubles: List[DoubleOption], direction_evs: List[DirectionEV]) -> Optional[DoubleOption]:
        """策略B(进取): EV最高方向 + 任意次高方向，赔率>1.8"""
        # 找EV最高的方向
        sorted_evs = sorted(direction_evs, key=lambda x: x.ev, reverse=True)
        if len(sorted_evs) < 2:
            return None
        
        best_dir = sorted_evs[0].direction
        
        # 找包含最佳方向的赔率最高的双选
        valid = [d for d in doubles 
                 if (d.direction1 == best_dir or d.direction2 == best_dir) 
                 and d.market_odds > 1.8]
        
        if not valid:
            return None
        return max(valid, key=lambda x: x.market_odds)
    
    def _select_by_strategy_C(self, single_options: List[SingleOption], 
                             double_options: List[DoubleOption],
                             direction_evs: List[DirectionEV]) -> Tuple[Optional[SingleOption], Optional[DoubleOption]]:
        """策略C(门槛): EV>5%选单选, 0<EV<5%选双选
        
        返回: (单选选项, 双选选项)
        - 如果有高EV(>5%)单选方向，返回该单选
        - 否则如果有正EV双选，返回该双选
        """
        # 找高EV单选
        high_ev_singles = [s for s in single_options if s.is_high_value]
        best_single = max(high_ev_singles, key=lambda x: x.ev) if high_ev_singles else None
        
        # 找正EV双选
        positive_doubles = [d for d in double_options if d.both_value and d.market_odds > 1.8]
        best_double = max(positive_doubles, key=lambda x: x.market_odds) if positive_doubles else None
        
        return best_single, best_double
    
    def analyze_match_full(self, match_id: int, match_date: str, league: str,
                          home_team: str, away_team: str, match_time: str,
                          prob_home: float, prob_draw: float, prob_away: float,
                          odds_home: float, odds_draw: float, odds_away: float,
                          confidence: float) -> MatchAnalysis:
        """完整分析一场比赛"""
        
        direction_evs, single_options, double_options = self._analyze_match(
            prob_home, prob_draw, prob_away,
            odds_home, odds_draw, odds_away,
            confidence
        )
        
        # 各策略推荐
        rec_A = self._select_by_strategy_A(double_options)
        rec_B = self._select_by_strategy_B(double_options, direction_evs)
        single_C, double_C = self._select_by_strategy_C(single_options, double_options, direction_evs)
        
        # 综合评分（基于最高EV）
        max_ev = max([d.ev for d in direction_evs]) if direction_evs else 0
        score = max_ev * confidence * 100  # 放大便于排序
        
        return MatchAnalysis(
            match_id=match_id,
            match_date=match_date,
            league=league,
            home_team=home_team,
            away_team=away_team,
            match_time=match_time,
            prob_home=prob_home,
            prob_draw=prob_draw,
            prob_away=prob_away,
            odds_home=odds_home,
            odds_draw=odds_draw,
            odds_away=odds_away,
            confidence=confidence,
            direction_evs=direction_evs,
            single_options=single_options,
            double_options=double_options,
            recommended_A=rec_A,
            recommended_B=rec_B,
            recommended_C=double_C,  # 策略C返回双选部分
            score=score
        )
    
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
    
    def collect_candidates(self, db: Session, date_str: str = None) -> List[MatchAnalysis]:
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
            
            odds_rec = db.query(Odds).filter(Odds.match_id == m.id).first()
            if not odds_rec:
                continue
            
            p_home = pred.home_win_prob or 0
            p_draw = pred.draw_prob or 0
            p_away = pred.away_win_prob or 0
            
            o_home = odds_rec.home_win or 0
            o_draw = odds_rec.draw or 0
            o_away = odds_rec.away_win or 0
            
            if o_home <= 1.0 or o_draw <= 1.0 or o_away <= 1.0:
                continue
            
            analysis = self.analyze_match_full(
                match_id=m.id,
                match_date=date_str,
                league=m.league or "",
                home_team=m.home_team.name if m.home_team else "未知",
                away_team=m.away_team.name if m.away_team else "未知",
                match_time=m.match_time.strftime("%H:%M") if m.match_time else "",
                prob_home=p_home,
                prob_draw=p_draw,
                prob_away=p_away,
                odds_home=o_home,
                odds_draw=o_draw,
                odds_away=o_away,
                confidence=pred.confidence or 0
            )
            candidates.append(analysis)
        
        return candidates
    
    def _get_odds_range(self, odds: float) -> str:
        """获取赔率区间"""
        for label, low, high in self.ODDS_RANGES:
            if low <= odds < high:
                return label
        return "其他"
    
    def backtest_strategy(
        self,
        db: Session,
        strategy: StrategyType,
        start_date: str,
        end_date: str,
        min_odds: float = 1.8
    ) -> BacktestResult:
        """回测指定策略"""
        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
        
        records = []
        current = start
        
        while current <= end:
            date_str = current.isoformat()
            candidates = self.collect_candidates(db, date_str)
            
            for c in candidates:
                # 根据策略选择双选
                selected = None
                if strategy == StrategyType.CONSERVATIVE:
                    selected = c.recommended_A
                elif strategy == StrategyType.AGGRESSIVE:
                    selected = c.recommended_B
                elif strategy == StrategyType.THRESHOLD:
                    selected = c.recommended_C
                
                if not selected:
                    continue
                if selected.market_odds < min_odds:
                    continue
                
                # 查询实际结果
                match = db.query(Match).filter(Match.id == c.match_id).first()
                if not match or match.status != MatchStatus.FINISHED:
                    continue
                if match.home_score is None or match.away_score is None:
                    continue
                
                # 判断实际结果
                if match.home_score > match.away_score:
                    actual = "home"
                elif match.home_score < match.away_score:
                    actual = "away"
                else:
                    actual = "draw"
                
                # 判断是否命中
                is_hit = (actual == selected.direction1 or 
                         actual == selected.direction2)
                
                profit = selected.market_odds - 1 if is_hit else -1
                
                records.append({
                    "match_id": c.match_id,
                    "match_date": date_str,
                    "league": c.league,
                    "home_team": c.home_team,
                    "away_team": c.away_team,
                    "directions": f"{DIRECTION_CN.get(selected.direction1, selected.direction1)}+"
                                 f"{DIRECTION_CN.get(selected.direction2, selected.direction2)}",
                    "prob_sum": selected.prob_sum,
                    "market_odds": selected.market_odds,
                    "ev1": selected.ev1,
                    "ev2": selected.ev2,
                    "avg_ev": selected.avg_ev,
                    "actual_result": DIRECTION_CN.get(actual, actual),
                    "is_hit": is_hit,
                    "profit": profit,
                    "odds_range": self._get_odds_range(selected.market_odds)
                })
            
            current += timedelta(days=1)
        
        # 统计
        return self._compile_result(strategy, records)
    
    def _compile_result(self, strategy: StrategyType, records: List[Dict]) -> BacktestResult:
        """编译回测结果"""
        if not records:
            return BacktestResult(
                strategy=strategy,
                total_bets=0,
                total_hits=0,
                hit_rate=0,
                avg_odds=0,
                avg_ev=0,
                total_profit=0,
                roi=0
            )
        
        total = len(records)
        hits = sum(1 for r in records if r["is_hit"])
        total_profit = sum(r["profit"] for r in records)
        avg_odds = sum(r["market_odds"] for r in records) / total
        avg_ev = sum(r["avg_ev"] for r in records) / total
                    
        # 真实EV = 平均命中率 × 平均赔率 - 1
        avg_hit_rate = sum(r["prob_sum"] for r in records) / total
        real_ev = avg_hit_rate * avg_odds - 1
        
        # 按赔率区间分组
        by_range: Dict[str, List[Dict]] = {}
        for r in records:
            by_range.setdefault(r["odds_range"], []).append(r)
        
        range_stats = {}
        for label, _, _ in self.ODDS_RANGES:
            if label in by_range:
                recs = by_range[label]
                t = len(recs)
                h = sum(1 for r in recs if r["is_hit"])
                p = sum(r["profit"] for r in recs)
                range_stats[label] = {
                    "count": t,
                    "hits": h,
                    "hit_rate": round(h / t * 100, 2) if t > 0 else 0,
                    "avg_odds": round(sum(r["market_odds"] for r in recs) / t, 3),
                    "avg_ev": round(sum(r["avg_ev"] for r in recs) / t * 100, 2),
                    "roi": round(p / t * 100, 2)
                }
        
        # 按联赛分组
        by_league: Dict[str, List[Dict]] = {}
        for r in records:
            by_league.setdefault(r["league"], []).append(r)
        
        league_stats = {}
        for league, recs in by_league.items():
            t = len(recs)
            h = sum(1 for r in recs if r["is_hit"])
            p = sum(r["profit"] for r in recs)
            league_stats[league] = {
                "count": t,
                "hits": h,
                "hit_rate": round(h / t * 100, 2) if t > 0 else 0,
                "avg_odds": round(sum(r["market_odds"] for r in recs) / t, 3),
                "roi": round(p / t * 100, 2)
            }
        
        return BacktestResult(
            strategy=strategy,
            total_bets=total,
            total_hits=hits,
            hit_rate=round(hits / total * 100, 2) if total > 0 else 0,
            avg_odds=round(avg_odds, 3),
            avg_ev=round(avg_ev * 100, 2),
            total_profit=round(total_profit, 4),
            roi=round(total_profit / total * 100, 2),
            by_odds_range=range_stats,
            by_league=league_stats,
            records=records[:100]  # 最多返回100条
        )
    
    def backtest_compare(
        self,
        db: Session,
        start_date: str,
        end_date: str,
        min_odds: float = 1.8
    ) -> CompareResult:
        """对比3种策略"""
        result_A = self.backtest_strategy(db, StrategyType.CONSERVATIVE, start_date, end_date, min_odds)
        result_B = self.backtest_strategy(db, StrategyType.AGGRESSIVE, start_date, end_date, min_odds)
        result_C = self.backtest_strategy(db, StrategyType.THRESHOLD, start_date, end_date, min_odds)
        
        # 找出最佳策略
        results = [
            (StrategyType.CONSERVATIVE, result_A.roi),
            (StrategyType.AGGRESSIVE, result_B.roi),
            (StrategyType.THRESHOLD, result_C.roi),
        ]
        best = max(results, key=lambda x: x[1])
        
        return CompareResult(
            strategy_A=result_A,
            strategy_B=result_B,
            strategy_C=result_C,
            best_strategy=best[0],
            best_roi=best[1]
        )
    
    def get_today_analysis(self, db: Session) -> Dict[str, Any]:
        """获取今日分析"""
        candidates = self.collect_candidates(db)
        
        # 按评分排序
        sorted_candidates = sorted(candidates, key=lambda x: x.score, reverse=True)
        
        result = []
        for c in sorted_candidates:
            item = {
                "match_id": c.match_id,
                "league": c.league,
                "home_team": c.home_team,
                "away_team": c.away_team,
                "match_time": c.match_time,
                "direction_evs": [
                    {
                        "direction": DIRECTION_CN.get(d.direction, d.direction),
                        "prob": round(d.prob, 4),
                        "odds": d.odds,
                        "ev": round(d.ev * 100, 2),
                        "is_value": d.is_value,
                        "is_high_value": d.is_high_value,
                    }
                    for d in c.direction_evs
                ],
                "strategy_A": None,
                "strategy_B": None,
                "strategy_C": None,
            }
            
            if c.recommended_A:
                item["strategy_A"] = {
                    "directions": f"{DIRECTION_CN.get(c.recommended_A.direction1)}+"
                                 f"{DIRECTION_CN.get(c.recommended_A.direction2)}",
                    "prob_sum": round(c.recommended_A.prob_sum, 4),
                    "market_odds": round(c.recommended_A.market_odds, 3),
                    "avg_ev": round(c.recommended_A.avg_ev * 100, 2),
                }
            
            if c.recommended_B:
                item["strategy_B"] = {
                    "directions": f"{DIRECTION_CN.get(c.recommended_B.direction1)}+"
                                 f"{DIRECTION_CN.get(c.recommended_B.direction2)}",
                    "prob_sum": round(c.recommended_B.prob_sum, 4),
                    "market_odds": round(c.recommended_B.market_odds, 3),
                    "avg_ev": round(c.recommended_B.avg_ev * 100, 2),
                }
            
            if c.recommended_C:
                item["strategy_C"] = {
                    "directions": f"{DIRECTION_CN.get(c.recommended_C.direction1)}+"
                                 f"{DIRECTION_CN.get(c.recommended_C.direction2)}",
                    "prob_sum": round(c.recommended_C.prob_sum, 4),
                    "market_odds": round(c.recommended_C.market_odds, 3),
                    "avg_ev": round(c.recommended_C.avg_ev * 100, 2),
                }
            
            result.append(item)
        
        return {
            "date": date.today().isoformat(),
            "total_matches": len(result),
            "candidates": result
        }
    
    def backtest_compare_detailed(
        self,
        db: Session,
        start_date: str,
        end_date: str,
        min_odds: float = 1.8
    ) -> Dict[str, Any]:
        """对比3种策略（增强版，返回详细记录）"""
        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
        
        # 收集所有日期的所有比赛
        all_matches_by_date: Dict[str, List] = {}
        current = start
        while current <= end:
            date_str = current.isoformat()
            candidates = self.collect_candidates(db, date_str)
            all_matches_by_date[date_str] = candidates
            current += timedelta(days=1)
        
        # 策略结果
        strategy_results = {
            "A": {"records": [], "bets": [], "total_bets": 0, "total_hits": 0, "total_profit": 0},
            "B": {"records": [], "bets": [], "total_bets": 0, "total_hits": 0, "total_profit": 0},
            "C": {"records": [], "bets": [], "total_bets": 0, "total_hits": 0, "total_profit": 0},
        }
        
        # 处理每个日期的每场比赛
        for date_str, candidates in all_matches_by_date.items():
            for c in candidates:
                # 查询实际结果
                match = db.query(Match).filter(Match.id == c.match_id).first()
                if not match or match.status != MatchStatus.FINISHED:
                    continue
                if match.home_score is None or match.away_score is None:
                    continue
                
                # 判断实际结果
                if match.home_score > match.away_score:
                    actual = "home"
                elif match.home_score < match.away_score:
                    actual = "away"
                else:
                    actual = "draw"
                
                actual_cn = DIRECTION_CN.get(actual, actual)
                
                # 处理每个策略
                for strategy_key, strategy_type in [("A", StrategyType.CONSERVATIVE), ("B", StrategyType.AGGRESSIVE), ("C", StrategyType.THRESHOLD)]:
                    selected = None
                    selection_reason = ""
                    
                    if strategy_type == StrategyType.CONSERVATIVE:
                        selected = c.recommended_A
                        if selected:
                            selection_reason = f"两方向EV都为正: EV1={selected.ev1*100:.1f}%, EV2={selected.ev2*100:.1f}%, 赔率={selected.market_odds:.3f}"
                    elif strategy_type == StrategyType.AGGRESSIVE:
                        selected = c.recommended_B
                        if selected:
                            # 找EV最高的方向
                            sorted_evs = sorted(c.direction_evs, key=lambda x: x.ev, reverse=True)
                            best_dir = sorted_evs[0].direction if sorted_evs else ""
                            selection_reason = f"EV最高方向({DIRECTION_CN.get(best_dir, best_dir)}={sorted_evs[0].ev*100:.1f}%) + 次高方向, 赔率={selected.market_odds:.3f}"
                    else:
                        selected = c.recommended_C
                        if selected:
                            selection_reason = f"EV>5%选单选或0<EV<5%选双选, 赔率={selected.market_odds:.3f}"
                    
                    if not selected:
                        continue
                    if selected.market_odds < min_odds:
                        continue
                    
                    # 判断是否命中
                    is_hit = (actual == selected.direction1 or actual == selected.direction2)
                    profit = selected.market_odds - 1 if is_hit else -1
                    
                    # 记录
                    record = {
                        "match_id": c.match_id,
                        "match_date": date_str,
                        "league": c.league,
                        "home_team": c.home_team,
                        "away_team": c.away_team,
                        "model_probs": {
                            "home": c.prob_home,
                            "draw": c.prob_draw,
                            "away": c.prob_away
                        },
                        "odds": {
                            "home": c.odds_home,
                            "draw": c.odds_draw,
                            "away": c.odds_away
                        },
                        "direction_evs": [{
                            "direction": DIRECTION_CN.get(d.direction, d.direction),
                            "prob": round(d.prob * 100, 1),
                            "odds": d.odds,
                            "ev": round(d.ev * 100, 1)
                        } for d in c.direction_evs],
                        "selected": {
                            "directions": f"{DIRECTION_CN.get(selected.direction1)}+{DIRECTION_CN.get(selected.direction2)}",
                            "prob_sum": round(selected.prob_sum * 100, 1),
                            "market_odds": round(selected.market_odds, 3),
                            "avg_ev": round(selected.avg_ev * 100, 1)
                        },
                        "selection_reason": selection_reason,
                        "actual_result": actual_cn,
                        "is_hit": is_hit,
                        "profit": round(profit, 3),
                        "odds_range": self._get_odds_range(selected.market_odds)
                    }
                    
                    strategy_results[strategy_key]["records"].append(record)
                    if is_hit:
                        strategy_results[strategy_key]["total_hits"] += 1
                    strategy_results[strategy_key]["total_profit"] += profit
        
        # 编译结果
        compiled = {}
        for key in ["A", "B", "C"]:
            records = strategy_results[key]["records"]
            total = len(records)
            hits = strategy_results[key]["total_hits"]
            profit = strategy_results[key]["total_profit"]
            
            # 按赔率区间分组
            by_range: Dict[str, List] = {}
            for r in records:
                by_range.setdefault(r["odds_range"], []).append(r)
            
            range_stats = {}
            for label, _, _ in self.ODDS_RANGES:
                if label in by_range:
                    recs = by_range[label]
                    t = len(recs)
                    h = sum(1 for r in recs if r["is_hit"])
                    p = sum(r["profit"] for r in recs)
                    range_stats[label] = {
                        "count": t,
                        "hits": h,
                        "hit_rate": round(h / t * 100, 2) if t > 0 else 0,
                        "avg_odds": round(sum(r["selected"]["market_odds"] for r in recs) / t, 3),
                        "roi": round(p / t * 100, 2)
                    }
            
            compiled[key] = {
                "total_bets": total,
                "total_hits": hits,
                "hit_rate": round(hits / total * 100, 2) if total > 0 else 0,
                "avg_odds": round(sum(r["selected"]["market_odds"] for r in records) / total, 3) if total > 0 else 0,
                "avg_ev": round(sum(r["selected"]["avg_ev"] for r in records) / total, 1) if total > 0 else 0,
                "roi": round(profit / total * 100, 2) if total > 0 else 0,
                "by_odds_range": range_stats,
                "records": records[:100]  # 最多返回100条
            }
        
        # 找出最佳策略
        best_key = max(["A", "B", "C"], key=lambda k: compiled[k]["roi"])
        
        return {
            "strategy_A": compiled["A"],
            "strategy_B": compiled["B"],
            "strategy_C": compiled["C"],
            "best_strategy": best_key,
            "best_roi": compiled[best_key]["roi"]
        }
    
    def get_candidates_detail(
        self,
        db: Session,
        target_date: str,
        min_odds: float = 1.8
    ) -> Dict[str, Any]:
        """获取指定日期的所有候选比赛详情（包含选择原因）"""
        candidates = self.collect_candidates(db, target_date)
        
        result = []
        for c in candidates:
            item = {
                "match_id": c.match_id,
                "league": c.league,
                "home_team": c.home_team,
                "away_team": c.away_team,
                "match_time": c.match_time,
                "model_probs": {
                    "home": round(c.prob_home * 100, 1),
                    "draw": round(c.prob_draw * 100, 1),
                    "away": round(c.prob_away * 100, 1)
                },
                "odds": {
                    "home": c.odds_home,
                    "draw": c.odds_draw,
                    "away": c.odds_away
                },
                "confidence": round(c.confidence * 100, 1),
                "direction_evs": [],
                "all_doubles": [],
                "strategy_A": {"selected": False, "reason": "", "details": None},
                "strategy_B": {"selected": False, "reason": "", "details": None},
                "strategy_C": {"selected": False, "reason": "", "details": None},
            }
            
            # 方向EV
            for d in c.direction_evs:
                item["direction_evs"].append({
                    "direction": DIRECTION_CN.get(d.direction, d.direction),
                    "prob": round(d.prob * 100, 1),
                    "odds": d.odds,
                    "implied_prob": round((1/d.odds) * 100, 1) if d.odds > 0 else 0,
                    "ev": round(d.ev * 100, 1),
                    "is_value": d.is_value,
                    "is_high_value": d.is_high_value
                })
            
            # 所有双选组合
            for d in c.double_options:
                item["all_doubles"].append({
                    "directions": f"{DIRECTION_CN.get(d.direction1)}+{DIRECTION_CN.get(d.direction2)}",
                    "prob_sum": round(d.prob_sum * 100, 1),
                    "market_odds": round(d.market_odds, 3),
                    "ev1": round(d.ev1 * 100, 1),
                    "ev2": round(d.ev2 * 100, 1),
                    "avg_ev": round(d.avg_ev * 100, 1),
                    "both_value": d.both_value
                })
            
            # 策略A
            if c.recommended_A:
                item["strategy_A"]["selected"] = True
                item["strategy_A"]["reason"] = f"两方向EV都为正: EV1={c.recommended_A.ev1*100:.1f}%, EV2={c.recommended_A.ev2*100:.1f}%"
                item["strategy_A"]["details"] = {
                    "directions": f"{DIRECTION_CN.get(c.recommended_A.direction1)}+{DIRECTION_CN.get(c.recommended_A.direction2)}",
                    "prob_sum": round(c.recommended_A.prob_sum * 100, 1),
                    "market_odds": round(c.recommended_A.market_odds, 3),
                    "avg_ev": round(c.recommended_A.avg_ev * 100, 1)
                }
            else:
                item["strategy_A"]["reason"] = "无满足条件的双选(两方向EV都为正且赔率>1.8)"
            
            # 策略B
            if c.recommended_B:
                sorted_evs = sorted(c.direction_evs, key=lambda x: x.ev, reverse=True)
                best_dir = sorted_evs[0].direction if sorted_evs else ""
                item["strategy_B"]["selected"] = True
                item["strategy_B"]["reason"] = f"EV最高方向({DIRECTION_CN.get(best_dir, best_dir)}={sorted_evs[0].ev*100:.1f}%)配次高方向"
                item["strategy_B"]["details"] = {
                    "directions": f"{DIRECTION_CN.get(c.recommended_B.direction1)}+{DIRECTION_CN.get(c.recommended_B.direction2)}",
                    "prob_sum": round(c.recommended_B.prob_sum * 100, 1),
                    "market_odds": round(c.recommended_B.market_odds, 3),
                    "avg_ev": round(c.recommended_B.avg_ev * 100, 1)
                }
            else:
                item["strategy_B"]["reason"] = "无满足条件的双选(包含EV最高方向且赔率>1.8)"
            
            # 策略C
            if c.recommended_C:
                item["strategy_C"]["selected"] = True
                item["strategy_C"]["reason"] = "EV>5%选单选或0<EV<5%选双选"
                item["strategy_C"]["details"] = {
                    "directions": f"{DIRECTION_CN.get(c.recommended_C.direction1)}+{DIRECTION_CN.get(c.recommended_C.direction2)}",
                    "prob_sum": round(c.recommended_C.prob_sum * 100, 1),
                    "market_odds": round(c.recommended_C.market_odds, 3),
                    "avg_ev": round(c.recommended_C.avg_ev * 100, 1)
                }
            else:
                item["strategy_C"]["reason"] = "无满足条件的双选"
            
            result.append(item)
        
        return {
            "date": target_date,
            "total_matches": len(result),
            "matches": result
        }


# 单例
_service_v2: Optional[ValueDoubleServiceV2] = None


def get_value_double_service_v2() -> ValueDoubleServiceV2:
    global _service_v2
    if _service_v2 is None:
        _service_v2 = ValueDoubleServiceV2()
    return _service_v2
