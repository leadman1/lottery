"""
联赛参数配置 - 通用大小球模型框架
每个联赛可独立配置全部预测参数
"""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class LeagueParams:
    """联赛参数 - 用于大小球4模型集成预测"""
    # 基本标识
    league_code: str           # 数据库 league 字段值, 如 "SWE", "FIN", "NOR"
    league_name: str           # 显示名称, 如 "瑞典超"
    
    # 场均进球参数
    avg_goals_league: float = 3.16   # 联赛历史场均总进球 λ₀
    negbin_theta: float = 4.8        # 负二项分布 θ (离散度参数)
    actual_over_rate: float = 0.553  # 联赛实际 Over 2.5 率
    
    # Poisson 模型参数
    poisson_min_games: int = 3       # 球队数据最低场次要求
    poisson_att_def_min: float = 0.3 # 攻防系数下限
    
    # Elo 模型参数
    elo_k: int = 20                   # Elo K 值
    elo_home_adv: float = 100.0      # Elo 主场优势分
    elo_bucket_size: int = 50        # Elo差值分桶粒度
    elo_min_samples: int = 5         # 分桶最少样本数
    
    # 赛季基线模型参数
    baseline_min_games: int = 3       # 赛季基线最低场次
    
    # 近期形态模型参数
    form_n_games: int = 5             # 近期形态窗口
    form_team_weight: float = 0.5     # 主客队权重
    
    # 投票规则
    vote_majority_4: int = 3          # 4模型多数阈值
    vote_unanimous_4: int = 4         # 4模型一致
    vote_majority_3: int = 2          # 3模型多数阈值
    vote_unanimous_3: int = 3         # 3模型一致
    
    # 数据库路径
    db_path: str = ""                 # 联赛数据库路径


# ============================================================
# 预配置联赛参数
# ============================================================

# 瑞典超 (Allsvenskan) - 基于3481场历史数据
SWE_PARAMS = LeagueParams(
    league_code="SWE",
    league_name="瑞典超",
    avg_goals_league=3.16,
    negbin_theta=4.8,
    actual_over_rate=0.553,
    poisson_min_games=3,
    elo_k=20,
    elo_home_adv=100.0,
    elo_bucket_size=50,
    elo_min_samples=5,
    baseline_min_games=3,
    form_n_games=5,
)

# 芬超 (Veikkausliiga) - 基于历史数据
FIN_PARAMS = LeagueParams(
    league_code="FIN",
    league_name="芬超",
    avg_goals_league=2.6,
    negbin_theta=4.5,
    actual_over_rate=0.52,
    poisson_min_games=3,
    elo_k=20,
    elo_home_adv=80.0,
    elo_bucket_size=50,
    elo_min_samples=5,
    baseline_min_games=3,
    form_n_games=5,
)

# 挪超 (Eliteserien)
NOR_PARAMS = LeagueParams(
    league_code="NOR",
    league_name="挪超",
    avg_goals_league=3.17,
    negbin_theta=5.0,
    actual_over_rate=0.625,
    poisson_min_games=3,
    elo_k=20,
    elo_home_adv=120.0,
    elo_bucket_size=50,
    elo_min_samples=5,
    baseline_min_games=3,
    form_n_games=5,
)

# K联赛 (K League 1)
KLEAGUE_PARAMS = LeagueParams(
    league_code="K1",
    league_name="K联赛",
    avg_goals_league=2.4,
    negbin_theta=4.2,
    actual_over_rate=0.45,
    poisson_min_games=3,
    elo_k=20,
    elo_home_adv=90.0,
    elo_bucket_size=50,
    elo_min_samples=5,
    baseline_min_games=3,
    form_n_games=5,
)


# 巴西甲 (Campeonato Brasileiro Série A) - 基于1319场历史数据
BRA_PARAMS = LeagueParams(
    league_code="BRA",
    league_name="巴西甲",
    avg_goals_league=2.51,
    negbin_theta=4.2,
    actual_over_rate=0.467,
    poisson_min_games=3,
    elo_k=20,
    elo_home_adv=100.0,
    elo_bucket_size=50,
    elo_min_samples=5,
    baseline_min_games=3,
    form_n_games=5,
)

# 欧冠 (UEFA Champions League) - 基于696场有比分数据
UCL_PARAMS = LeagueParams(
    league_code="UCL",
    league_name="欧冠",
    avg_goals_league=2.68,
    negbin_theta=4.5,
    actual_over_rate=0.491,
    poisson_min_games=3,
    elo_k=25,
    elo_home_adv=80.0,
    elo_bucket_size=50,
    elo_min_samples=5,
    baseline_min_games=3,
    form_n_games=5,
)


def get_league_params(league_code: str) -> LeagueParams:
    """按联赛代码获取参数"""
    mapping = {
        "SWE": SWE_PARAMS,
        "FIN": FIN_PARAMS,
        "NOR": NOR_PARAMS,
        "K1": KLEAGUE_PARAMS,
        "KLEAGUE": KLEAGUE_PARAMS,
        "BRA": BRA_PARAMS,
        "BRASILEIRAO": BRA_PARAMS,
        "UCL": UCL_PARAMS,
        "CHAMPIONSLEAGUE": UCL_PARAMS,
    }
    return mapping.get(league_code.upper(), SWE_PARAMS)
