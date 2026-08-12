"""
胜平负策略 - 经典投注策略
基于模型推荐方向投注，支持置信度/赔率等过滤器
"""
from typing import Dict, List

from app.services.backtest.core.registry import (
    StrategyPlugin, PluginRegistry,
    Prediction, MatchSnapshot, Trade, TradeResult
)
from app.services.backtest.core.strategy import StrategyDecision


class WinDrawWinStrategy(StrategyPlugin):
    """
    胜平负回测策略
    
    决策逻辑：
    - 投注方向 = 模型最大概率方向
    - 是否投注由过滤器链控制（置信度、赔率等）
    - 支持最小置信度、最小概率差等参数
    """
    name = "win_draw_win"
    display_name = "胜平负回测"
    description = "基于模型推荐方向投注胜平负，经典策略"
    
    def decide(
        self,
        prediction: Prediction,
        snapshot: MatchSnapshot,
        params: dict
    ) -> StrategyDecision:
        """
        策略决策
        
        参数:
        - min_prob_diff: 最小概率差（默认0.0）
        - min_confidence: 最小置信度（默认0.0）
        """
        direction = prediction.recommended
        if not direction:
            return StrategyDecision(should_bet=False, reason="无推荐方向")
        
        # 最小概率差检查
        min_prob_diff = params.get("min_prob_diff", 0.0)
        probs = sorted(
            [prediction.home_prob, prediction.draw_prob, prediction.away_prob],
            reverse=True
        )
        prob_diff = probs[0] - probs[1] if len(probs) > 1 else 0
        if prob_diff < min_prob_diff:
            return StrategyDecision(
                should_bet=False,
                direction=direction,
                reason=f"概率差不足({prob_diff:.1%}<{min_prob_diff:.1%})"
            )
        
        # 最小置信度检查
        min_confidence = params.get("min_confidence", 0.0)
        if prediction.confidence < min_confidence:
            return StrategyDecision(
                should_bet=False,
                direction=direction,
                reason=f"置信度不足({prediction.confidence:.1%}<{min_confidence:.1%})"
            )
        
        return StrategyDecision(
            should_bet=True,
            direction=direction,
            confidence=prediction.confidence,
            reason=f"推荐{direction}(概率{max(probs):.1%})"
        )
    
    def get_strategy_summary(self, trades: List[Trade], results: List[TradeResult]) -> dict:
        """胜平负策略专属统计"""
        if not trades:
            return {}
        
        # 按投注方向统计
        direction_stats = {"home": {"count": 0, "won": 0}, "draw": {"count": 0, "won": 0}, "away": {"count": 0, "won": 0}}
        for trade, result in zip(trades, results):
            if trade.direction in direction_stats:
                direction_stats[trade.direction]["count"] += 1
                if result.won:
                    direction_stats[trade.direction]["won"] += 1
        
        return {
            "by_direction": {
                k: {
                    "count": v["count"],
                    "won": v["won"],
                    "win_rate": v["won"] / v["count"] if v["count"] else 0,
                }
                for k, v in direction_stats.items()
            }
        }


# 注册策略
PluginRegistry.register_strategy("win_draw_win", WinDrawWinStrategy)
