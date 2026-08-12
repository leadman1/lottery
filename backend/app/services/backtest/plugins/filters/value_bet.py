"""
价值投注过滤器
"""
from app.services.backtest.core.registry import (
    FilterPlugin, PluginRegistry, 
    Prediction, MatchSnapshot
)


class ValueBetFilter(FilterPlugin):
    """
    价值投注过滤器
    只投注EV(期望值)超过阈值的方向
    """
    name = "value_bet"
    
    def should_bet(
        self, 
        prediction: Prediction, 
        snapshot: MatchSnapshot, 
        context: dict
    ) -> tuple[bool, str]:
        min_ev = context.get("min_ev", 0.03)
        
        # 计算推荐方向的EV
        direction = prediction.recommended
        odds = prediction.get_prob(direction)
        
        # 如果有真实赔率
        if direction == "home" and snapshot.odds_home:
            odds = snapshot.odds_home
        elif direction == "draw" and snapshot.odds_draw:
            odds = snapshot.odds_draw
        elif direction == "away" and snapshot.odds_away:
            odds = snapshot.odds_away
        
        prob = prediction.get_prob(direction)
        ev = prob * odds - 1
        
        if ev < min_ev:
            return False, f"EV {ev:.2%} < 阈值 {min_ev:.0%}"
        
        return True, f"EV {ev:.2%} >= {min_ev:.0%}"


# 注册插件
PluginRegistry.register_filter("value_bet", ValueBetFilter)
