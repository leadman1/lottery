"""
策略插件模块
"""
from .win_draw_win import WinDrawWinStrategy
from .cold_surprise import ColdSurpriseStrategy
from .value_bet import ValueBetStrategy

__all__ = [
    "WinDrawWinStrategy",
    "ColdSurpriseStrategy",
    "ValueBetStrategy",
]
