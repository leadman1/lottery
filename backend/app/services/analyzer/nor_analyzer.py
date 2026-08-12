"""
挪超联赛分析器 - 基于挪超历史数据的冷门发现与价值投注分析

挪超特点:
- 主场优势明显（主胜率47%）
- 平局率较低（24.9%）
- 大球联赛（场均进球多）
- 客胜高赔率区间价值明显
"""

import os
import sqlite3
from typing import Dict, List, Any, Optional
from .base_analyzer import LeagueAnalyzer, ValueBet, ColdSurprise, OddsTrap, AnalyzerRegistry


class NorwayEliteserienAnalyzer(LeagueAnalyzer):
    """挪超(挪威超级联赛)专用分析器"""
    
    def __init__(self, league_code: str = "NOR"):
        super().__init__(league_code)
        self.db_path = self._get_db_path()
        self._stats_cache: Optional[Dict] = None
    
    def _get_db_path(self) -> str:
        """获取挪超数据库路径"""
        base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))
        return os.path.join(base, "database", "挪超", "nor.db")
    
    def _get_connection(self):
        """获取数据库连接"""
        if not os.path.exists(self.db_path):
            return None
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def get_name(self) -> str:
        return "挪威超级联赛"
    
    def get_stats(self) -> Dict[str, Any]:
        """获取挪超基本统计"""
        if self._stats_cache:
            return self._stats_cache
            
        conn = self._get_connection()
        if not conn:
            return {"total_matches": 0}
        
        try:
            cursor = conn.cursor()
            
            # 总比赛数
            cursor.execute("SELECT COUNT(*) FROM matches WHERE score_home IS NOT NULL")
            total = cursor.fetchone()[0] or 0
            
            # 基本结果分布
            cursor.execute("""
                SELECT 
                    SUM(CASE WHEN score_home > score_away THEN 1 ELSE 0 END) as home_wins,
                    SUM(CASE WHEN score_home = score_away THEN 1 ELSE 0 END) as draws,
                    SUM(CASE WHEN score_home < score_away THEN 1 ELSE 0 END) as away_wins,
                    AVG(score_home + score_away) as avg_goals
                FROM matches WHERE score_home IS NOT NULL
            """)
            row = cursor.fetchone()
            
            hw = row['home_wins'] or 0
            d = row['draws'] or 0
            aw = row['away_wins'] or 0
            avg_goals = row['avg_goals'] or 0
            
            # 大球率
            cursor.execute("""
                SELECT COUNT(*) FROM matches 
                WHERE score_home IS NOT NULL AND (score_home + score_away) >= 2.5
            """)
            over_25 = cursor.fetchone()[0] or 0
            
            self._stats_cache = {
                "total_matches": total,
                "home_win_rate": round(hw / total, 3) if total > 0 else 0,
                "draw_rate": round(d / total, 3) if total > 0 else 0,
                "away_win_rate": round(aw / total, 3) if total > 0 else 0,
                "avg_goals": round(avg_goals, 2),
                "over_25_rate": round(over_25 / total, 3) if total > 0 else 0,
            }
            return self._stats_cache
        finally:
            conn.close()
    
    def get_value_bets(self) -> List[ValueBet]:
        """获取挪超价值投注机会"""
        conn = self._get_connection()
        if not conn:
            return []
        
        try:
            cursor = conn.cursor()
            value_bets = []
            
            # 客胜高赔率价值 (2.0-3.0区间)
            cursor.execute("""
                SELECT 
                    COUNT(*) as cnt,
                    SUM(CASE WHEN score_home < score_away THEN 1 ELSE 0 END) * 1.0 / COUNT(*) as actual_rate,
                    AVG(1.0 / odd_away) as implied_rate
                FROM matches
                WHERE score_home IS NOT NULL 
                    AND odd_away >= 2.0 AND odd_away < 3.0
            """)
            row = cursor.fetchone()
            if row and row['cnt'] >= 30:
                actual = row['actual_rate'] or 0
                implied = row['implied_rate'] or 0
                deviation = actual - implied
                if deviation > 0.01:
                    value_bets.append(ValueBet(
                        direction="away",
                        odds=3.0,
                        actual_prob=actual,
                        implied_prob=implied,
                        deviation=deviation,
                        confidence="medium" if deviation > 0.03 else "low",
                        reason=f"客胜赔率2.0-3.0区间，客队实际胜率高于市场预期",
                        evidence_count=row['cnt'],
                        ev_per_unit=deviation * 3.0,
                    ))
            
            return value_bets
        finally:
            conn.close()
    
    def get_cold_surprises(self) -> List[ColdSurprise]:
        """获取挪超冷门规律"""
        conn = self._get_connection()
        if not conn:
            return []
        
        try:
            cursor = conn.cursor()
            surprises = []
            
            # 主队热门时的客胜冷门
            cursor.execute("""
                SELECT 
                    COUNT(*) as cnt,
                    SUM(CASE WHEN score_home < score_away THEN 1 ELSE 0 END) * 1.0 / COUNT(*) as upset_rate
                FROM matches
                WHERE score_home IS NOT NULL 
                    AND odd_home >= 1.5 AND odd_home < 2.0
            """)
            row = cursor.fetchone()
            if row and row['cnt'] >= 50:
                upset_rate = row['upset_rate'] or 0
                if upset_rate > 0.30:
                    surprises.append(ColdSurprise(
                        favorite_odds_range="1.5-2.0",
                        upset_type="away_win",
                        historical_upset_rate=upset_rate,
                        confidence="high" if upset_rate > 0.35 else "medium",
                        reason=f"主队赔率1.5-2.0区间，客队赢球率{upset_rate*100:.1f}%",
                        evidence_count=row['cnt'],
                    ))
            
            return surprises
        finally:
            conn.close()
    
    def get_traps(self) -> List[OddsTrap]:
        """获取挪超赔率陷阱"""
        conn = self._get_connection()
        if not conn:
            return []
        
        try:
            cursor = conn.cursor()
            traps = []
            
            # 主胜赔率4.0-5.0陷阱
            cursor.execute("""
                SELECT 
                    COUNT(*) as cnt,
                    SUM(CASE WHEN score_home > score_away THEN 1 ELSE 0 END) * 1.0 / COUNT(*) as actual_rate,
                    AVG(1.0 / odd_home) as implied_rate
                FROM matches
                WHERE score_home IS NOT NULL 
                    AND odd_home >= 4.0 AND odd_home < 5.0
            """)
            row = cursor.fetchone()
            if row and row['cnt'] >= 30:
                actual = row['actual_rate'] or 0
                implied = row['implied_rate'] or 0
                if actual < implied - 0.03:  # 实际胜率显著低于隐含概率
                    traps.append(OddsTrap(
                        direction="home",
                        odds_range="4.0-5.0",
                        actual_rate=actual,
                        implied_rate=implied,
                        deviation=implied - actual,
                        risk_level="high" if implied - actual > 0.05 else "medium",
                        reason=f"主胜赔率4.0-5.0，实际胜率{actual*100:.1f}%低于隐含概率{implied*100:.1f}%",
                        evidence_count=row['cnt'],
                    ))
            
            return traps
        finally:
            conn.close()
    
    def analyze_value_bets(self) -> List[ValueBet]:
        """分析挪超价值投注机会（实现抽象方法）"""
        return self.get_value_bets()
    
    def detect_cold_surprises(self) -> List[ColdSurprise]:
        """发现挪超冷门规律（实现抽象方法）"""
        return self.get_cold_surprises()
    
    def detect_traps(self) -> List[OddsTrap]:
        """识别挪超赔率陷阱（实现抽象方法）"""
        return self.get_traps()


# 注册挪超分析器
_nor_analyzer = NorwayEliteserienAnalyzer()
AnalyzerRegistry.register("NOR", _nor_analyzer)
AnalyzerRegistry.register("挪超", _nor_analyzer)
AnalyzerRegistry.register("NORWAY", _nor_analyzer)
