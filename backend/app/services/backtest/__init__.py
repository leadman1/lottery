"""
回测系统 - 开放式可扩展框架
"""
from .core.engine import BacktestCore
from .core.registry import PluginRegistry
from .core.config import BacktestConfig

__all__ = [
    "BacktestCore",
    "PluginRegistry", 
    "BacktestConfig",
]
