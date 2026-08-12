"""
瑞典超级联赛分析器 - 基于瑞典超历史数据的冷门发现与价值投注分析
"""

import os
import sqlite3
from typing import Dict, List, Any, Optional
from .base_analyzer import LeagueAnalyzer, ValueBet, ColdSurprise, OddsTrap, AnalyzerRegistry


class SwedenSuperAnalyzer(LeagueAnalyzer):
    """瑞典超级联赛专用分析器"""
    
    def __init__(self, league_code: str = "SWE"):
        super().__init__(league_code)
        self.db_path = self._get_db_path()
        self._stats_cache: Optional[Dict] = None
    
    def _get_db_path(self) -> str:
        """获取瑞典超数据库路径"""
        base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))
        return os.path.join(base, "database", "瑞典历史数据", "swe.db")
    
    def _get_connection(self):
        """获取数据库连接"""
        if not os.path.exists(self.db_path):
            return None
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def get_name(self) -> str:
        return "瑞典超级联赛"
    
    def get_stats(self) -> Dict[str, Any]:
        """获取瑞典超基本统计"""
        if self._stats_cache:
            return self._stats_cache
        
        conn = self._get_connection()
        if not conn:
            return {
                'total_matches': 0,
                'home_win_rate': 0,
                'draw_rate': 0,
                'away_win_rate': 0,
                'avg_goals': 0,
                'over_25_rate': 0,
            }
        
        c = conn.cursor()
        
        c.execute("SELECT COUNT(*) FROM matches WHERE score_home IS NOT NULL")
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
        
        c.execute("""
            SELECT 
                SUM(CASE WHEN score_home > score_away THEN 1 ELSE 0 END) as home_wins,
                SUM(CASE WHEN score_home = score_away THEN 1 ELSE 0 END) as draws,
                SUM(CASE WHEN score_home < score_away THEN 1 ELSE 0 END) as away_wins,
                SUM(score_home + score_away) as total_goals
            FROM matches WHERE score_home IS NOT NULL
        """)
        row = c.fetchone()
        
        self._stats_cache = {
            'total_matches': total,
            'home_win_rate': row['home_wins'] / total * 100,
            'draw_rate': row['draws'] / total * 100,
            'away_win_rate': row['away_wins'] / total * 100,
            'avg_goals': row['total_goals'] / total if row['total_goals'] else 0,
            'over_25_rate': 0,
        }
        
        conn.close()
        return self._stats_cache
    
    def _analyze_odds_range(self, min_odds: float, max_odds: float, direction: str,
                            odds_field: str, win_condition: str) -> Optional[Dict]:
        """分析指定赔率区间的价值"""
        conn = self._get_connection()
        if not conn:
            return None
        
        c = conn.cursor()
        
        try:
            c.execute(f"""
                SELECT COUNT(*) FROM matches 
                WHERE {odds_field} >= ? AND {odds_field} < ? AND score_home IS NOT NULL
            """, (min_odds, max_odds))
            count = c.fetchone()[0]
            
            if count < 30:
                conn.close()
                return None
            
            c.execute(f"""
                SELECT COUNT(*) FROM matches 
                WHERE {odds_field} >= ? AND {odds_field} < ? AND {win_condition}
            """, (min_odds, max_odds))
            wins = c.fetchone()[0]
            actual_prob = wins / count
            
            mid_odds = (min_odds + max_odds) / 2
            implied_prob = 1 / mid_odds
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
        except Exception:
            if conn:
                conn.close()
            return None
    
    def analyze_value_bets(self) -> List[ValueBet]:
        """分析瑞典超价值投注机会"""
        value_bets = []
        
        # 1. 主场强势区间 (赔率1.8-2.2)
        result = self._analyze_odds_range(1.8, 2.2, "home", "odd_home",
                                         "score_home > score_away")
        if result and result['deviation'] > 0.03:
            ev = self.calculate_ev(result['actual_prob'], result['mid_odds'])
            value_bets.append(ValueBet(
                direction="home",
                odds=result['mid_odds'],
                actual_prob=result['actual_prob'],
                implied_prob=result['implied_prob'],
                deviation=result['deviation'],
                confidence="high" if result['count'] > 200 else "medium",
                reason=f"瑞典超主场优势明显，主胜赔率{result['odds_range']}区间实际胜率({result['actual_prob']*100:.1f}%)高于隐含概率",
                evidence_count=result['count'],
                ev_per_unit=ev
            ))
        
        # 2. 高赔率客胜价值
        result = self._analyze_odds_range(5.0, 12.0, "away", "odd_away",
                                         "score_home < score_away")
        if result and result['deviation'] > 0.03:
            ev = self.calculate_ev(result['actual_prob'], result['mid_odds'])
            if ev > 0.03:
                value_bets.append(ValueBet(
                    direction="away",
                    odds=result['mid_odds'],
                    actual_prob=result['actual_prob'],
                    implied_prob=result['implied_prob'],
                    deviation=result['deviation'],
                    confidence="medium",
                    reason=f"高赔率客胜({result['odds_range']})区间存在价值机会",
                    evidence_count=result['count'],
                    ev_per_unit=ev
                ))
        
        return value_bets
    
    def detect_cold_surprises(self) -> List[ColdSurprise]:
        """发现瑞典超冷门规律"""
        cold_surprises = []
        conn = self._get_connection()
        if not conn:
            return cold_surprises
        
        c = conn.cursor()
        
        try:
            c.execute("""
                SELECT COUNT(*) FROM matches 
                WHERE odd_home < 1.8 AND score_home IS NOT NULL
            """)
            total = c.fetchone()[0]
            
            if total > 20:
                c.execute("""
                    SELECT COUNT(*) FROM matches 
                    WHERE odd_home < 1.8 AND score_home < score_away
                """)
                upset = c.fetchone()[0]
                upset_rate = upset / total
                
                cold_surprises.append(ColdSurprise(
                    direction="away_win",
                    expected_winner="home",
                    actual_winner="away",
                    upset_rate=upset_rate,
                    confidence="medium",
                    reason=f"强队主场赔率<1.8时冷门率{upset_rate*100:.1f}%",
                    evidence_count=total
                ))
        except Exception:
            pass
        
        conn.close()
        return cold_surprises
    
    def detect_traps(self) -> List[OddsTrap]:
        """识别瑞典超赔率陷阱"""
        traps = []
        
        # 中等平局赔率陷阱
        result = self._analyze_odds_range(3.0, 3.5, "draw", "odd_draw",
                                         "score_home = score_away")
        if result and result['deviation'] < -0.08:
            traps.append(OddsTrap(
                direction="draw",
                odds=result['mid_odds'],
                implied_prob=result['implied_prob'],
                actual_rate=result['actual_prob'],
                trap_strength=abs(result['deviation']) * 2,
                warning=f"瑞典超平局赔率{result['odds_range']}区间实际平率偏低，小心陷阱"
            ))
        
        return traps


# 注册瑞典超分析器
_swe_analyzer = SwedenSuperAnalyzer()
AnalyzerRegistry.register("SWE", _swe_analyzer)
AnalyzerRegistry.register("瑞典超", _swe_analyzer)
