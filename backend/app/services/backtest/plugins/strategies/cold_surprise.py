"""
冷门策略 - 冷门投注回测策略
基于9因子冷门评分系统，只在触发冷门预警时投注冷门方向
"""
from typing import Dict, List

from app.services.backtest.core.registry import (
    StrategyPlugin, PluginRegistry,
    Prediction, MatchSnapshot, Trade, TradeResult
)
from app.services.backtest.core.strategy import StrategyDecision


class ColdSurpriseStrategy(StrategyPlugin):
    """
    冷门回测策略
    
    决策逻辑：
    - 仅当冷门评分 ≥ 阈值（默认5.0）时投注
    - 投注方向 = 冷门方向（热门方的对立面）
    - 可配置强冷门模式（≥7.0）
    
    参数:
    - min_cold_score: 最低冷门评分（默认5.0）
    - require_strong_cold: 是否只投强冷门（默认False）
    """
    name = "cold_surprise"
    display_name = "冷门回测"
    description = "9因子冷门评分系统，冷门预警时投注冷门方向"
    
    def decide(
        self,
        prediction: Prediction,
        snapshot: MatchSnapshot,
        params: dict
    ) -> StrategyDecision:
        """
        策略决策
        """
        min_cold_score = params.get("min_cold_score", 5.0)
        require_strong_cold = params.get("require_strong_cold", False)
        
        # 检查冷门评分
        if not hasattr(prediction, 'cold_score') or prediction.cold_score is None:
            return StrategyDecision(should_bet=False, reason="无冷门评分数据")
        
        # 检查是否触发冷门预警
        if require_strong_cold:
            if not prediction.is_strong_cold:
                return StrategyDecision(
                    should_bet=False,
                    reason=f"非强冷门(评分{prediction.cold_score}，需≥7.0)"
                )
        else:
            if not prediction.is_cold:
                return StrategyDecision(
                    should_bet=False,
                    reason=f"非冷门预警(评分{prediction.cold_score}，需≥{min_cold_score})"
                )
        
        # 检查最低评分
        if prediction.cold_score < min_cold_score:
            return StrategyDecision(
                should_bet=False,
                reason=f"冷门评分不足({prediction.cold_score}<{min_cold_score})"
            )
        
        # 投注冷门方向
        direction = prediction.cold_direction
        if not direction:
            return StrategyDecision(should_bet=False, reason="无冷门方向")
        
        return StrategyDecision(
            should_bet=True,
            direction=direction,
            confidence=prediction.confidence,
            reason=f"冷门预警({prediction.cold_score}分): {prediction.cold_reason or ''}",
            extra={
                "cold_score": prediction.cold_score,
                "cold_favorite": prediction.cold_favorite,
            }
        )
    
    def get_trade_extra(self, prediction: Prediction, snapshot: MatchSnapshot) -> dict:
        """冷门策略专属交易字段"""
        return {
            "strategy_cold_score": round(prediction.cold_score, 1) if prediction.cold_score else 0,
            "strategy_cold_favorite": prediction.cold_favorite,
        }
    
    def get_strategy_summary(self, trades: List[Trade], results: List[TradeResult]) -> dict:
        """冷门策略专属统计"""
        if not trades:
            return {}
        
        # 按冷门评分区间统计
        score_bins = {
            "5.0-6.0": {"count": 0, "won": 0},
            "6.0-7.0": {"count": 0, "won": 0},
            "7.0+": {"count": 0, "won": 0},
        }
        
        for trade, result in zip(trades, results):
            score = trade.prediction.cold_score if trade.prediction else 0
            if score >= 7.0:
                bin_key = "7.0+"
            elif score >= 6.0:
                bin_key = "6.0-7.0"
            else:
                bin_key = "5.0-6.0"
            
            score_bins[bin_key]["count"] += 1
            if result.won:
                score_bins[bin_key]["won"] += 1
        
        return {
            "by_score_bin": {
                k: {
                    "count": v["count"],
                    "won": v["won"],
                    "win_rate": v["won"] / v["count"] if v["count"] else 0,
                }
                for k, v in score_bins.items()
            }
        }


# 注册策略
PluginRegistry.register_strategy("cold_surprise", ColdSurpriseStrategy)
