"""
价值投注策略 - 价值发现回测策略
基于模型概率与市场赔率的EV分析，只在EV为正时投注
"""
from typing import Dict, List

from app.services.backtest.core.registry import (
    StrategyPlugin, PluginRegistry,
    Prediction, MatchSnapshot, Trade, TradeResult
)
from app.services.backtest.core.strategy import StrategyDecision


class ValueBetStrategy(StrategyPlugin):
    """
    价值投注回测策略
    
    决策逻辑：
    - 投注方向 = 模型认为EV为正且最高的方向
    - 需要市场赔率数据
    - 可配置最低EV阈值
    
    参数:
    - min_ev: 最低期望值（默认0.03）
    """
    name = "value_bet"
    display_name = "价值投注回测"
    description = "EV为正时投注，寻找被市场低估的方向"
    
    def decide(
        self,
        prediction: Prediction,
        snapshot: MatchSnapshot,
        params: dict
    ) -> StrategyDecision:
        """
        策略决策
        """
        min_ev = params.get("min_ev", 0.03)
        
        # 计算各方向EV
        odds_map = {
            "home": prediction.odds_home or (snapshot.odds_home if snapshot else None),
            "draw": prediction.odds_draw or (snapshot.odds_draw if snapshot else None),
            "away": prediction.odds_away or (snapshot.odds_away if snapshot else None),
        }
        
        ev_results = []
        for direction in ["home", "draw", "away"]:
            odds = odds_map.get(direction)
            prob = prediction.get_prob(direction)
            if odds and odds > 0:
                ev = prob * odds - 1
                ev_results.append({
                    "direction": direction,
                    "ev": ev,
                    "odds": odds,
                    "prob": prob,
                })
        
        if not ev_results:
            return StrategyDecision(should_bet=False, reason="无赔率数据")
        
        # 找到EV最高的方向
        best = max(ev_results, key=lambda x: x["ev"])
        
        # 检查EV是否达到阈值
        if best["ev"] < min_ev:
            return StrategyDecision(
                should_bet=False,
                reason=f"最高EV不足({best['ev']:.1%}<{min_ev:.1%})"
            )
        
        # 方向概率检查：模型概率应大于隐含概率
        implied_prob = 1 / best["odds"] if best["odds"] > 0 else 1
        if best["prob"] <= implied_prob:
            return StrategyDecision(
                should_bet=False,
                reason=f"模型概率未超隐含概率({best['prob']:.1%}≤{implied_prob:.1%})"
            )
        
        return StrategyDecision(
            should_bet=True,
            direction=best["direction"],
            confidence=prediction.confidence,
            reason=f"价值投注({best['direction']}, EV={best['ev']:.1%}, 赔率{best['odds']:.2f})",
            extra={
                "value_ev": round(best["ev"] * 100, 1),
                "value_odds": best["odds"],
            }
        )
    
    def get_trade_extra(self, prediction: Prediction, snapshot: MatchSnapshot) -> dict:
        """价值投注策略专属交易字段"""
        return {
            "strategy_value_ev": round(prediction.value_ev * 100, 1) if prediction.value_ev else None,
            "strategy_value_direction": prediction.value_direction,
        }
    
    def get_strategy_summary(self, trades: List[Trade], results: List[TradeResult]) -> dict:
        """价值投注策略专属统计"""
        if not trades:
            return {}
        
        # 按EV区间统计
        ev_bins = {
            "0-5%": {"count": 0, "won": 0, "stake": 0.0, "profit": 0.0},
            "5-10%": {"count": 0, "won": 0, "stake": 0.0, "profit": 0.0},
            "10%+": {"count": 0, "won": 0, "stake": 0.0, "profit": 0.0},
        }
        
        for trade, result in zip(trades, results):
            ev = trade.prediction.value_ev if trade.prediction and trade.prediction.value_ev else 0
            if ev >= 0.10:
                bin_key = "10%+"
            elif ev >= 0.05:
                bin_key = "5-10%"
            else:
                bin_key = "0-5%"
            
            ev_bins[bin_key]["count"] += 1
            ev_bins[bin_key]["stake"] += trade.stake
            ev_bins[bin_key]["profit"] += result.profit
            if result.won:
                ev_bins[bin_key]["won"] += 1
        
        return {
            "by_ev_bin": {
                k: {
                    "count": v["count"],
                    "won": v["won"],
                    "win_rate": v["won"] / v["count"] if v["count"] else 0,
                    "roi": v["profit"] / v["stake"] if v["stake"] else 0,
                    "profit": round(v["profit"], 2),
                }
                for k, v in ev_bins.items()
            }
        }


# 注册策略
PluginRegistry.register_strategy("value_bet", ValueBetStrategy)
