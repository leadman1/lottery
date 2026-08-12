"""
通用大小球模型框架 (Over/Under Framework v1.0)
==============================================
4模型集成投票系统，用于大小球(Over 2.5)预测。
支持跨联赛参数化调用，独立联赛独立校准。

模型:
  1. 泊松(球队λ) - Poisson with team-specific attack/defense
  2. Elo进失球    - Rolling Elo→goal mapping
  3. 赛季基线     - Season rolling over rate
  4. 近期形态     - Last N matches form

投票规则:
  - 4模型: 3/4多数=推荐, 4/4一致=高置信度, 2/2分歧=跳过
  - 3模型: 2/3多数=推荐, 3/3一致=高置信度
"""

from .core import (
    ModelPoisson,
    ModelEloGoals,
    ModelSeasonBaseline,
    ModelRecentForm,
    OverUnderPredictor,
)

from .params import (
    LeagueParams,
    SWE_PARAMS,
    FIN_PARAMS,
    NOR_PARAMS,
    KLEAGUE_PARAMS,
    get_league_params,
)

__version__ = "1.0.0"
