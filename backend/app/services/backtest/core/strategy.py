"""
策略插件基类 - 回测策略抽象
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any

from .registry import Prediction, MatchSnapshot, Trade, TradeResult


@dataclass
class StrategyDecision:
    """策略决策结果"""
    should_bet: bool = False
    direction: Optional[str] = None      # home/draw/away
    reason: Optional[str] = None         # 决策原因
    confidence: Optional[float] = None   # 策略修正后的置信度
    extra: Dict[str, Any] = field(default_factory=dict)  # 额外信息


class StrategyPlugin(ABC):
    """
    回测策略插件基类
    
    策略是回测系统的核心差异点，决定：
    - 是否投注（should_bet）
    - 投注方向（direction）
    - 投注置信度（confidence）
    
    不同策略（胜平负、冷门、价值投注等）实现不同的决策逻辑，
    共享数据源、预测器、过滤器、评估器等基础设施。
    """
    name: str = "base"
    display_name: str = "基础策略"
    description: str = "基础策略"
    
    @abstractmethod
    def decide(
        self,
        prediction: Prediction,
        snapshot: MatchSnapshot,
        params: dict
    ) -> StrategyDecision:
        """
        策略决策：判断是否投注及投注方向
        
        Args:
            prediction: 预测结果（含模型概率、冷门评分等）
            snapshot: 比赛快照
            params: 策略参数
            
        Returns:
            StrategyDecision 决策结果
        """
        pass
    
    def get_trade_extra(self, prediction: Prediction, snapshot: MatchSnapshot) -> dict:
        """
        获取交易额外字段（用于详细记录展示）
        默认返回空，策略可覆盖添加专属字段
        """
        return {}
    
    def get_strategy_summary(self, trades: List[Trade], results: List[TradeResult]) -> dict:
        """
        获取策略专属统计
        默认返回空，策略可覆盖添加专属统计
        """
        return {}
