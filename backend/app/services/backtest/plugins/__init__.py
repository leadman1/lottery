"""
插件模块
"""
from .data_sources.history_db import HistoryDataSource
from .predictors.v3_fusion import V3FusionPredictor
from .predictors.real_engine_predictor import RealEnginePredictor
from .filters.confidence import ConfidenceFilter
from .filters.value_bet import ValueBetFilter
from .filters.odds_range import OddsRangeFilter
from .filters.cold_surprise import ColdSurpriseFilter, ColdDirectionFilter
from .evaluators.hit_rate import HitRateEvaluator
from .evaluators.roi import ROIEvaluator
from .strategies.win_draw_win import WinDrawWinStrategy
from .strategies.cold_surprise import ColdSurpriseStrategy
from .strategies.value_bet import ValueBetStrategy

__all__ = [
    "HistoryDataSource",
    "V3FusionPredictor",
    "RealEnginePredictor", 
    "ConfidenceFilter",
    "ValueBetFilter",
    "OddsRangeFilter",
    "ColdSurpriseFilter",
    "ColdDirectionFilter",
    "HitRateEvaluator",
    "ROIEvaluator",
    "WinDrawWinStrategy",
    "ColdSurpriseStrategy",
    "ValueBetStrategy",
]
