"""
K联赛预测系统 - 六维分析框架
包含：D-G-H-F-S-X（方向-让球-大小球-半全场-比分-总进球）
"""
from .league_params import LeagueParams, get_league_params, K1_PARAMS, K2_PARAMS
from .dc_poisson import DixonColesModel, predict_match
from .over_under_engine import OverUnderPredictor
from .handicap_engine import HandicapAnalyzer

__all__ = [
    'LeagueParams',
    'get_league_params',
    'K1_PARAMS',
    'K2_PARAMS',
    'DixonColesModel',
    'predict_match',
    'OverUnderPredictor',
    'HandicapAnalyzer',
]
