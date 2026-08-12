"""
核心模块
"""
from .engine import BacktestCore
from .registry import PluginRegistry
from .config import BacktestConfig
from .strategy import StrategyPlugin, StrategyDecision

__all__ = ["BacktestCore", "PluginRegistry", "BacktestConfig", "StrategyPlugin", "StrategyDecision"]
