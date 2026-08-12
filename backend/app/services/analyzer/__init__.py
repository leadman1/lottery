"""
联赛分析器模块

提供每个联赛独立的冷门发现与价值投注分析框架
"""

from .base_analyzer import (
    LeagueAnalyzer,
    AnalyzerRegistry,
    ValueBet,
    ColdSurprise,
    OddsTrap,
)

# 导入并注册各联赛分析器
from .kleague_analyzer import KLeagueAnalyzer, _kleague_analyzer
from .swe_analyzer import SwedenSuperAnalyzer, _swe_analyzer
from .nor_analyzer import NorwayEliteserienAnalyzer, _nor_analyzer

__all__ = [
    'LeagueAnalyzer',
    'AnalyzerRegistry',
    'ValueBet',
    'ColdSurprise',
    'OddsTrap',
    'KLeagueAnalyzer',
    'SwedenSuperAnalyzer',
    'NorwayEliteserienAnalyzer',
]
