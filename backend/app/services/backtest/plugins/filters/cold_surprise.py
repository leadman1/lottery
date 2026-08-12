"""
冷门过滤器插件
根据冷门评分过滤交易
"""
from typing import Tuple
from app.services.backtest.core.registry import (
    FilterPlugin, PluginRegistry,
    Prediction, MatchSnapshot
)


class ColdSurpriseFilter(FilterPlugin):
    """
    冷门过滤器
    
    根据配置过滤冷门投注：
    - 只保留触发冷门预警的比赛
    - 可设置最低冷门评分阈值
    """
    name = "cold_surprise"
    
    def should_bet(
        self, 
        prediction: Prediction, 
        snapshot: MatchSnapshot,
        context: dict
    ) -> Tuple[bool, str]:
        """
        判断是否应该投注
        
        Args:
            prediction: 预测结果（包含冷门评分）
            snapshot: 比赛快照
            context: 过滤配置
            
        Returns:
            (是否通过, 原因)
        """
        # 获取配置参数
        min_cold_score = context.get("min_cold_score", 5.0)
        require_strong_cold = context.get("require_strong_cold", False)
        min_threshold = context.get("min_threshold", 5.0)
        
        # 检查冷门评分是否存在
        if not hasattr(prediction, 'cold_score') or prediction.cold_score is None:
            return False, "无冷门评分数据"
        
        # 检查是否触发冷门预警
        if require_strong_cold:
            if not prediction.is_strong_cold:
                return False, f"非强冷门(需≥7.0分)"
        else:
            if not prediction.is_cold:
                return False, f"非冷门预警(需≥{min_threshold}分)"
        
        # 检查最低评分阈值
        if prediction.cold_score < min_cold_score:
            return False, f"冷门评分不足({prediction.cold_score}<{min_cold_score})"
        
        return True, f"冷门预警({prediction.cold_score}分)"


class ColdDirectionFilter(FilterPlugin):
    """
    冷门方向过滤器
    
    只保留投注方向与冷门方向一致的比赛
    """
    name = "cold_direction"
    
    def should_bet(
        self, 
        prediction: Prediction, 
        snapshot: MatchSnapshot,
        context: dict
    ) -> Tuple[bool, str]:
        """
        判断是否应该投注
        
        Args:
            prediction: 预测结果
            snapshot: 比赛快照
            context: 过滤配置
            
        Returns:
            (是否通过, 原因)
        """
        # 检查是否触发冷门
        if not hasattr(prediction, 'is_cold') or not prediction.is_cold:
            return False, "非冷门"
        
        # 检查方向是否一致
        if prediction.cold_direction and prediction.recommended == prediction.cold_direction:
            return True, f"冷门方向一致({prediction.cold_direction})"
        
        return False, f"方向不一致(推荐:{prediction.recommended},冷门:{prediction.cold_direction})"


# 注册插件
PluginRegistry.register_filter("cold_surprise", ColdSurpriseFilter)
PluginRegistry.register_filter("cold_direction", ColdDirectionFilter)
