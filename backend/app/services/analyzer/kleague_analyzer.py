"""
K联赛分析器 - 基于K联赛历史数据的冷门发现与价值投注分析

K联赛特点:
- 主场优势极弱(很多队伍甚至主场劣势)
- 平局率较高
- 冷门频发
- 客队赢盘率相对较高
"""

import os
import sqlite3
from typing import Dict, List, Any, Optional
from .base_analyzer import LeagueAnalyzer, ValueBet, ColdSurprise, OddsTrap, AnalyzerRegistry


class KLeagueAnalyzer(LeagueAnalyzer):
    """K联赛专用分析器"""
    
    def __init__(self, league_code: str = "K1"):
        super().__init__(league_code)
        self.db_path = self._get_db_path()
        self._stats_cache: Optional[Dict] = None
    
    def _get_db_path(self) -> str:
        """获取K联赛数据库路径"""
        base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))
        return os.path.join(base, "database", "K联赛", "history.db")
    
    def _get_connection(self):
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def get_name(self) -> str:
        return "韩国K联赛"
    
    def get_stats(self) -> Dict[str, Any]:
        """获取K联赛基本统计"""
        if self._stats_cache:
            return self._stats_cache
        
        conn = self._get_connection()
        c = conn.cursor()
        
        # 总比赛数
        c.execute("SELECT COUNT(*) FROM matches WHERE odd_home IS NOT NULL")
        total = c.fetchone()[0]
        
        if total == 0:
            conn.close()
            return {
                'total_matches': 0,
                'home_win_rate': 0,
                'draw_rate': 0,
                'away_win_rate': 0,
                'avg_goals': 0,
                'over_25_rate': 0,
            }
        
        # 胜负平统计
        c.execute("""
            SELECT 
                SUM(CASE WHEN score_home > score_away THEN 1 ELSE 0 END) as home_wins,
                SUM(CASE WHEN score_home = score_away THEN 1 ELSE 0 END) as draws,
                SUM(CASE WHEN score_home < score_away THEN 1 ELSE 0 END) as away_wins,
                SUM(score_home + score_away) as total_goals,
                SUM(CASE WHEN score_home + score_away > 2 THEN 1 ELSE 0 END) as over_25
            FROM matches WHERE score_home IS NOT NULL
        """)
        row = c.fetchone()
        
        self._stats_cache = {
            'total_matches': total,
            'home_win_rate': row['home_wins'] / total * 100,
            'draw_rate': row['draws'] / total * 100,
            'away_win_rate': row['away_wins'] / total * 100,
            'avg_goals': row['total_goals'] / total,
            'over_25_rate': row['over_25'] / total * 100,
        }
        
        conn.close()
        return self._stats_cache
    
    def _analyze_odds_range(self, min_odds: float, max_odds: float, direction: str,
                            odds_field: str, win_condition: str) -> Optional[Dict]:
        """分析指定赔率区间的价值"""
        conn = self._get_connection()
        c = conn.cursor()
        
        c.execute(f"""
            SELECT COUNT(*) FROM matches 
            WHERE {odds_field} >= ? AND {odds_field} < ? AND score_home IS NOT NULL
        """, (min_odds, max_odds))
        count = c.fetchone()[0]
        
        if count < 30:
            conn.close()
            return None
        
        # 计算实际胜率
        c.execute(f"""
            SELECT COUNT(*) FROM matches 
            WHERE {odds_field} >= ? AND {odds_field} < ? AND {win_condition}
        """, (min_odds, max_odds))
        wins = c.fetchone()[0]
        actual_prob = wins / count
        
        # 隐含概率
        mid_odds = (min_odds + max_odds) / 2
        implied_prob = 1 / mid_odds
        
        # 偏差
        deviation = actual_prob - implied_prob
        
        conn.close()
        
        return {
            'direction': direction,
            'odds_range': f"{min_odds}-{max_odds}",
            'count': count,
            'actual_prob': actual_prob,
            'implied_prob': implied_prob,
            'deviation': deviation,
            'mid_odds': mid_odds,
        }
    
    def analyze_value_bets(self) -> List[ValueBet]:
        """分析K联赛价值投注机会"""
        value_bets = []
        
        # 1. 客胜高赔率价值 (6.0+)
        result = self._analyze_odds_range(6.0, 15.0, "away", "odd_away", 
                                          "score_home < score_away")
        if result and result['deviation'] > 0.03:
            ev = self.calculate_ev(result['actual_prob'], result['mid_odds'])
            confidence = "high" if result['count'] > 200 else "medium" if result['count'] > 100 else "low"
            value_bets.append(ValueBet(
                direction="away",
                odds=result['mid_odds'],
                actual_prob=result['actual_prob'],
                implied_prob=result['implied_prob'],
                deviation=result['deviation'],
                confidence=confidence,
                reason=f"客胜赔率{result['odds_range']}区间实际胜率({result['actual_prob']*100:.1f}%)高于隐含概率({result['implied_prob']*100:.1f}%)",
                evidence_count=result['count'],
                ev_per_unit=ev
            ))
        
        # 2. 中等主胜赔率陷阱 (4.0-5.0) - 实际是反向价值
        result = self._analyze_odds_range(4.0, 5.0, "home", "odd_home",
                                          "score_home > score_away")
        if result and result['deviation'] < -0.05:
            ev = self.calculate_ev(result['actual_prob'], result['mid_odds'])
            # 反向投注客胜
            away_result = self._analyze_odds_range(4.0, 5.0, "away", "odd_away",
                                                   "score_home < score_away")
            if away_result:
                away_ev = self.calculate_ev(away_result['actual_prob'], away_result['mid_odds'])
                value_bets.append(ValueBet(
                    direction="away",
                    odds=away_result['mid_odds'],
                    actual_prob=away_result['actual_prob'],
                    implied_prob=away_result['implied_prob'],
                    deviation=away_result['deviation'],
                    confidence="high" if away_result['count'] > 100 else "medium",
                    reason=f"主胜赔率4.0-5.0区间主队实际胜率仅{result['actual_prob']*100:.1f}%，存在大量冷门，可投注客胜",
                    evidence_count=away_result['count'],
                    ev_per_unit=away_ev
                ))
        
        # 3. 高赔率平局价值 (3.6+)
        result = self._analyze_odds_range(3.6, 8.0, "draw", "odd_draw",
                                          "score_home = score_away")
        if result and result['deviation'] > 0.02:
            ev = self.calculate_ev(result['actual_prob'], result['mid_odds'])
            if ev > 0.05:  # EV > 5%
                value_bets.append(ValueBet(
                    direction="draw",
                    odds=result['mid_odds'],
                    actual_prob=result['actual_prob'],
                    implied_prob=result['implied_prob'],
                    deviation=result['deviation'],
                    confidence="medium",
                    reason=f"高平局赔率({result['odds_range']})区间实际平率({result['actual_prob']*100:.1f}%)高于隐含概率",
                    evidence_count=result['count'],
                    ev_per_unit=ev
                ))
        
        return value_bets
    
    def detect_cold_surprises(self) -> List[ColdSurprise]:
        """发现K联赛冷门规律"""
        cold_surprises = []
        conn = self._get_connection()
        c = conn.cursor()
        
        # 1. 低赔率主队冷门 (主队赔率<2.0但输球)
        c.execute("""
            SELECT COUNT(*) FROM matches 
            WHERE odd_home < 2.0 AND score_home IS NOT NULL
        """)
        total_low = c.fetchone()[0]
        
        c.execute("""
            SELECT COUNT(*) FROM matches 
            WHERE odd_home < 2.0 AND score_home < score_away
        """)
        upset_low = c.fetchone()[0]
        
        if total_low > 50:
            upset_rate = upset_low / total_low
            cold_surprises.append(ColdSurprise(
                direction="away_win",
                expected_winner="home",
                actual_winner="away",
                upset_rate=upset_rate,
                confidence="high" if total_low > 200 else "medium",
                reason=f"主队赔率<2.0时冷门率{upset_rate*100:.1f}%({upset_low}/{total_low}场)",
                evidence_count=total_low
            ))
        
        # 2. 中等赔率主队冷门 (主队赔率2.5-3.5)
        c.execute("""
            SELECT COUNT(*) FROM matches 
            WHERE odd_home >= 2.5 AND odd_home < 3.5 AND score_home IS NOT NULL
        """)
        total_mid = c.fetchone()[0]
        
        c.execute("""
            SELECT COUNT(*) FROM matches 
            WHERE odd_home >= 2.5 AND odd_home < 3.5 AND score_home < score_away
        """)
        upset_mid = c.fetchone()[0]
        
        if total_mid > 50:
            upset_rate = upset_mid / total_mid
            cold_surprises.append(ColdSurprise(
                direction="away_win",
                expected_winner="home/draw",
                actual_winner="away",
                upset_rate=upset_rate,
                confidence="high",
                reason=f"主队赔率2.5-3.5区间冷门率{upset_rate*100:.1f}%({upset_mid}/{total_mid}场)，客队赢球概率被低估",
                evidence_count=total_mid
            ))
        
        conn.close()
        return cold_surprises
    
    def detect_traps(self) -> List[OddsTrap]:
        """识别K联赛赔率陷阱"""
        traps = []
        
        # 1. 平局赔率陷阱 (2.8-3.2)
        result = self._analyze_odds_range(2.8, 3.2, "draw", "odd_draw",
                                         "score_home = score_away")
        if result and result['deviation'] < -0.05:
            trap_strength = abs(result['deviation']) * 2
            traps.append(OddsTrap(
                direction="draw",
                odds=result['mid_odds'],
                implied_prob=result['implied_prob'],
                actual_rate=result['actual_prob'],
                trap_strength=trap_strength,
                warning=f"平局赔率{result['odds_range']}区间实际平率({result['actual_prob']*100:.1f}%)远低于赔率暗示({result['implied_prob']*100:.1f}%)，陷阱！"
            ))
        
        # 2. 亚盘0球上盘陷阱
        conn = self._get_connection()
        c = conn.cursor()
        c.execute("""
            SELECT COUNT(*) FROM matches WHERE ah_handicap = 0
        """)
        total_ah0 = c.fetchone()[0]
        
        if total_ah0 > 100:
            c.execute("""
                SELECT COUNT(*) FROM matches 
                WHERE ah_handicap = 0 AND score_home > score_away
            """)
            upper = c.fetchone()[0]
            upper_rate = upper / total_ah0
            
            if upper_rate < 0.45:
                traps.append(OddsTrap(
                    direction="home_ah",
                    odds=2.0,
                    implied_prob=0.5,
                    actual_rate=upper_rate,
                    trap_strength=(0.5 - upper_rate) * 2,
                    warning=f"亚盘0球主队赢盘率仅{upper_rate*100:.1f}%({upper}/{total_ah0}场)，远低于50%，主队被高估"
                ))
        
        conn.close()
        return traps


# 注册K联赛分析器
_registry_holder = AnalyzerRegistry  # 避免IDE警告
_kleague_analyzer = KLeagueAnalyzer()
AnalyzerRegistry.register("K1", _kleague_analyzer)
AnalyzerRegistry.register("K2", _kleague_analyzer)
AnalyzerRegistry.register("韩K", _kleague_analyzer)
AnalyzerRegistry.register("韩职", _kleague_analyzer)
