"""
置信度过滤器
"""
from app.services.backtest.core.registry import (
    FilterPlugin, PluginRegistry, 
    Prediction, MatchSnapshot
)


class ConfidenceFilter(FilterPlugin):
    """
    置信度过滤器
    只有置信度超过阈值的预测才进行投注
    """
    name = "confidence_gate"
    
    def should_bet(
        self, 
        prediction: Prediction, 
        snapshot: MatchSnapshot, 
        context: dict
    ) -> tuple[bool, str]:
        threshold = context.get("threshold", 0.45)
        
        if prediction.confidence < threshold:
            return False, f"置信度 {prediction.confidence:.2%} < 阈值 {threshold:.0%}"
        
        return True, f"置信度 {prediction.confidence:.2%} >= {threshold:.0%}"


# 注册插件
PluginRegistry.register_filter("confidence_gate", ConfidenceFilter)
