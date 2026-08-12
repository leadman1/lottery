"""
命中率评估器
"""
from typing import List, Dict, Any
from collections import Counter

from app.services.backtest.core.registry import (
    EvaluatorPlugin, PluginRegistry, 
    Trade, TradeResult
)


class HitRateEvaluator(EvaluatorPlugin):
    """
    命中率评估器
    计算各种维度的命中率
    """
    name = "hit_rate"
    
    def evaluate(
        self, 
        trades: List[Trade], 
        results: List[TradeResult]
    ) -> Dict[str, Any]:
        if not results:
            return {
                "total_trades": 0,
                "win_rate": 0,
                "hits": 0,
            }
        
        total = len(results)
        wins = sum(1 for r in results if r.won)
        
        # 按方向统计
        by_direction = {}
        for r in results:
            d = r.trade.direction
            if d not in by_direction:
                by_direction[d] = {"total": 0, "wins": 0}
            by_direction[d]["total"] += 1
            if r.won:
                by_direction[d]["wins"] += 1
        
        # 计算各方向命中率
        direction_stats = {}
        for d, stats in by_direction.items():
            direction_stats[d] = {
                "total": stats["total"],
                "wins": stats["wins"],
                "hit_rate": stats["wins"] / stats["total"] if stats["total"] > 0 else 0,
            }
        
        # 按赔率区间统计
        odds_ranges = self._group_by_odds(results)
        odds_stats = {}
        for range_name, range_results in odds_ranges.items():
            range_wins = sum(1 for r in range_results if r.won)
            odds_stats[range_name] = {
                "total": len(range_results),
                "wins": range_wins,
                "hit_rate": range_wins / len(range_results) if range_results else 0,
            }
        
        return {
            "total_trades": total,
            "hits": wins,
            "misses": total - wins,
            "win_rate": wins / total if total > 0 else 0,
            "by_direction": direction_stats,
            "by_odds_range": odds_stats,
        }
    
    def _group_by_odds(
        self, 
        results: List[TradeResult]
    ) -> Dict[str, List[TradeResult]]:
        """按赔率区间分组"""
        groups = {
            "low_odds": [],      # 1.5以下
            "medium_odds": [],    # 1.5-2.5
            "high_odds": [],      # 2.5以上
        }
        
        for r in results:
            odds = r.trade.odds
            if odds < 1.5:
                groups["low_odds"].append(r)
            elif odds < 2.5:
                groups["medium_odds"].append(r)
            else:
                groups["high_odds"].append(r)
        
        return groups


# 注册插件
PluginRegistry.register_evaluator("hit_rate", HitRateEvaluator)
