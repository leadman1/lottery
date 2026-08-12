"""
ROI评估器
"""
from typing import List, Dict, Any

from app.services.backtest.core.registry import (
    EvaluatorPlugin, PluginRegistry, 
    Trade, TradeResult
)


class ROIEvaluator(EvaluatorPlugin):
    """
    ROI(投资回报率)评估器
    计算各种收益率指标
    """
    name = "roi"
    
    def evaluate(
        self, 
        trades: List[Trade], 
        results: List[TradeResult]
    ) -> Dict[str, Any]:
        if not results:
            return {
                "total_stake": 0,
                "total_profit": 0,
                "roi": 0,
            }
        
        # 计算总投注
        total_stake = sum(r.trade.stake for r in results)
        
        # 计算总盈利
        total_profit = sum(r.profit for r in results)
        
        # ROI = 盈利 / 投注
        roi = total_profit / total_stake if total_stake > 0 else 0
        
        # 计算最大连续亏损
        max_drawdown, max_drawdown_pct = self._calc_max_drawdown(results)
        
        # 计算盈亏比
        wins = [r.profit for r in results if r.profit > 0]
        losses = [abs(r.profit) for r in results if r.profit < 0]
        
        avg_win = sum(wins) / len(wins) if wins else 0
        avg_loss = sum(losses) / len(losses) if losses else 0
        profit_loss_ratio = avg_win / avg_loss if avg_loss > 0 else 0
        
        # 计算期望值
        win_rate = len(wins) / len(results) if results else 0
        expected_value = (win_rate * avg_win) - ((1 - win_rate) * avg_loss)
        
        # ROI曲线
        equity_curve = self._calc_equity_curve(results)
        
        return {
            "total_stake": round(total_stake, 2),
            "total_profit": round(total_profit, 2),
            "roi": round(roi, 4),
            "roi_pct": round(roi * 100, 2),
            "max_drawdown": round(max_drawdown, 2),
            "max_drawdown_pct": round(max_drawdown_pct, 4),
            "profit_loss_ratio": round(profit_loss_ratio, 2),
            "avg_win": round(avg_win, 2),
            "avg_loss": round(avg_loss, 2),
            "expected_value": round(expected_value, 2),
            "win_rate": round(win_rate, 4),
            "equity_curve": [round(e, 2) for e in equity_curve[:50]],  # 限制数量
        }
    
    def _calc_max_drawdown(
        self, 
        results: List[TradeResult]
    ) -> tuple[float, float]:
        """计算最大回撤"""
        if not results:
            return 0, 0
        
        equity = 0
        peak = 0
        max_drawdown = 0
        max_drawdown_pct = 0
        
        for r in results:
            equity += r.profit
            if equity > peak:
                peak = equity
            
            drawdown = peak - equity
            if drawdown > max_drawdown:
                max_drawdown = drawdown
                max_drawdown_pct = drawdown / peak if peak > 0 else 0
        
        return max_drawdown, max_drawdown_pct
    
    def _calc_equity_curve(
        self, 
        results: List[TradeResult]
    ) -> List[float]:
        """计算权益曲线"""
        equity = 0
        curve = []
        
        for r in results:
            equity += r.profit
            curve.append(equity)
        
        return curve


# 注册插件
PluginRegistry.register_evaluator("roi", ROIEvaluator)
