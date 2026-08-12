"""
赔率范围过滤器
"""
from app.services.backtest.core.registry import (
    FilterPlugin, PluginRegistry, 
    Prediction, MatchSnapshot
)


class OddsRangeFilter(FilterPlugin):
    """
    赔率范围过滤器
    只投注赔率在指定范围内的比赛
    """
    name = "odds_range"
    
    def should_bet(
        self, 
        prediction: Prediction, 
        snapshot: MatchSnapshot, 
        context: dict
    ) -> tuple[bool, str]:
        min_odds = context.get("min", 1.5)
        max_odds = context.get("max", 5.0)
        
        # 获取推荐方向的赔率
        direction = prediction.recommended
        odds = None
        
        if direction == "home":
            odds = snapshot.odds_home
        elif direction == "draw":
            odds = snapshot.odds_draw
        elif direction == "away":
            odds = snapshot.odds_away
        
        if odds is None:
            return False, "无赔率数据"
        
        if odds < min_odds or odds > max_odds:
            return False, f"赔率 {odds:.2f} 不在范围 [{min_odds:.1f}, {max_odds:.1f}]"
        
        return True, f"赔率 {odds:.2f} 在范围内"


# 注册插件
PluginRegistry.register_filter("odds_range", OddsRangeFilter)
