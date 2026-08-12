"""
联赛参数配置 - K联赛预测系统
支持K1/K2/巴西甲/欧冠/挪超等多联赛特化参数
"""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class LeagueParams:
    """联赛参数 - 用于大小球4模型集成预测及让球分析"""
    # 基本标识
    league_code: str           # 联赛代码
    league_name: str           # 显示名称
    
    # 场均进球参数
    avg_goals_league: float = 2.5    # 联赛历史场均总进球 λ₀
    negbin_theta: float = 4.5        # 负二项分布 θ (离散度参数)
    actual_over_rate: float = 0.50   # 联赛实际 Over 2.5 率
    
    # Poisson 模型参数
    poisson_min_games: int = 3       # 球队数据最低场次要求
    poisson_att_def_min: float = 0.3 # 攻防系数下限
    poisson_lambda_cap: float = 2.5  # 泊松λ上界
    
    # Elo 模型参数
    elo_k: int = 20                  # Elo K 值
    elo_home_adv: float = 100.0      # Elo 主场优势分
    elo_home_bias: float = -40.0     # 主场偏移（K1=-80, K2=-20）
    elo_bucket_size: int = 50        # Elo差值分桶粒度
    elo_min_samples: int = 5         # 分桶最少样本数
    
    # Dixon-Coles 参数
    dc_rho: float = -0.05            # DC修正系数（K1=+0.05, 其他=-0.05）
    
    # 平局修正
    draw_delta: float = 0.05         # 平局率修正 δ_平
    
    # 赛季基线模型参数
    baseline_min_games: int = 3      # 赛季基线最低场次
    
    # 近期形态模型参数
    form_n_games: int = 5            # 近期形态窗口
    form_team_weight: float = 0.5    # 主客队权重
    
    # 投票规则
    vote_majority_4: int = 3         # 4模型多数阈值
    vote_majority_3: int = 2         # 3模型多数阈值
    
    # VR门禁
    vr_threshold_dir: float = 1.08   # 方向VR门禁（K1=1.08, K2=1.05）
    vr_threshold_ou_lo: float = 0.85 # 大小球VR门禁下限（K1=0.85）
    vr_threshold_ou_hi: float = 1.15 # 大小球VR门禁上限（K1=1.15）
    vr_threshold_ah: float = 1.10    # 让球VR门禁
    
    # BTTS阈值
    btts_threshold: float = 0.45     # BTTS阈值（K1=45%, 其他=50%）
    
    # 冷门触发总分
    upset_trigger_goals: float = 4.0 # 冷门触发总分
    
    # 让球赔率比法阈值
    handicap_oh_oa_win: float = 0.29   # 让胜阈值（oh/oa ≤ 0.29）
    handicap_oh_oa_loss: float = 1.91  # 让负阈值（oh/oa ≥ 1.91）
    handicap_oh_oa_high: float = 2.61  # 让负高置信阈值（oh/oa ≥ 2.61）


# ============================================================
# K联赛特化参数
# ============================================================

# K League 1 (韩国顶级联赛)
K1_PARAMS = LeagueParams(
    league_code="K1",
    league_name="K League 1",
    avg_goals_league=2.27,
    negbin_theta=4.2,
    actual_over_rate=0.38,
    poisson_lambda_cap=2.0,
    elo_k=20,
    elo_home_adv=90.0,
    elo_home_bias=-80.0,     # K1特殊：主场劣势全球最低
    dc_rho=0.05,             # K1特殊：正ρ修正低比分
    draw_delta=0.08,         # K1特殊：平局率30%全球最高
    vr_threshold_dir=1.08,
    vr_threshold_ou_lo=0.85,
    vr_threshold_ou_hi=1.15,
    btts_threshold=0.45,
    upset_trigger_goals=4.0,
)

# K League 2 (韩国次级联赛)
K2_PARAMS = LeagueParams(
    league_code="K2",
    league_name="K League 2",
    avg_goals_league=2.5,
    negbin_theta=4.3,
    actual_over_rate=0.42,
    poisson_lambda_cap=2.5,
    elo_k=20,
    elo_home_adv=80.0,
    elo_home_bias=-20.0,
    dc_rho=-0.05,
    draw_delta=0.04,
    vr_threshold_dir=1.05,
    vr_threshold_ou_lo=0.80,
    vr_threshold_ou_hi=1.20,
    btts_threshold=0.50,
    upset_trigger_goals=4.0,
)

# 巴西甲
BRA_PARAMS = LeagueParams(
    league_code="BRA",
    league_name="巴西甲",
    avg_goals_league=2.51,
    negbin_theta=4.2,
    actual_over_rate=0.467,
    poisson_lambda_cap=2.5,
    elo_k=20,
    elo_home_adv=100.0,
    elo_home_bias=-40.0,
    dc_rho=-0.05,
    draw_delta=0.04,
    vr_threshold_dir=1.05,
    vr_threshold_ou_lo=0.80,
    vr_threshold_ou_hi=1.20,
    btts_threshold=0.50,
    upset_trigger_goals=5.0,
)

# 欧冠
UCL_PARAMS = LeagueParams(
    league_code="UCL",
    league_name="欧冠",
    avg_goals_league=2.68,
    negbin_theta=4.5,
    actual_over_rate=0.491,
    poisson_lambda_cap=2.5,
    elo_k=25,
    elo_home_adv=80.0,
    elo_home_bias=-40.0,
    dc_rho=-0.05,
    draw_delta=0.05,
    vr_threshold_dir=1.05,
    vr_threshold_ou_lo=0.80,
    vr_threshold_ou_hi=1.20,
    btts_threshold=0.50,
    upset_trigger_goals=5.0,
)

# 挪超
NOR_PARAMS = LeagueParams(
    league_code="NOR",
    league_name="挪超",
    avg_goals_league=3.17,
    negbin_theta=5.0,
    actual_over_rate=0.625,
    poisson_lambda_cap=2.5,
    elo_k=20,
    elo_home_adv=120.0,
    elo_home_bias=-40.0,
    dc_rho=-0.05,
    draw_delta=0.04,
    vr_threshold_dir=1.05,
    vr_threshold_ou_lo=0.80,
    vr_threshold_ou_hi=1.20,
    btts_threshold=0.50,
    upset_trigger_goals=5.0,
)

# 瑞典超
SWE_PARAMS = LeagueParams(
    league_code="SWE",
    league_name="瑞典超",
    avg_goals_league=3.16,
    negbin_theta=4.8,
    actual_over_rate=0.553,
    poisson_lambda_cap=2.5,
    elo_k=20,
    elo_home_adv=100.0,
    elo_home_bias=-40.0,
    dc_rho=-0.05,
    draw_delta=0.04,
    vr_threshold_dir=1.05,
    vr_threshold_ou_lo=0.80,
    vr_threshold_ou_hi=1.20,
    btts_threshold=0.50,
    upset_trigger_goals=5.0,
)

# 芬超
FIN_PARAMS = LeagueParams(
    league_code="FIN",
    league_name="芬超",
    avg_goals_league=2.6,
    negbin_theta=4.5,
    actual_over_rate=0.52,
    poisson_lambda_cap=2.5,
    elo_k=20,
    elo_home_adv=80.0,
    elo_home_bias=-40.0,
    dc_rho=-0.05,
    draw_delta=0.04,
    vr_threshold_dir=1.05,
    vr_threshold_ou_lo=0.80,
    vr_threshold_ou_hi=1.20,
    btts_threshold=0.50,
    upset_trigger_goals=5.0,
)

# 默认参数（用于未配置的联赛）
DEFAULT_PARAMS = LeagueParams(
    league_code="DEFAULT",
    league_name="默认",
    avg_goals_league=2.6,
    negbin_theta=4.5,
    actual_over_rate=0.50,
    poisson_lambda_cap=2.5,
    elo_k=20,
    elo_home_adv=100.0,
    elo_home_bias=-40.0,
    dc_rho=-0.05,
    draw_delta=0.04,
    vr_threshold_dir=1.05,
    vr_threshold_ou_lo=0.80,
    vr_threshold_ou_hi=1.20,
    btts_threshold=0.50,
    upset_trigger_goals=5.0,
)


# 联赛参数映射表
LEAGUE_PARAMS_MAP = {
    "K1": K1_PARAMS,
    "K LEAGUE 1": K1_PARAMS,
    "韩K联": K1_PARAMS,
    "韩职": K1_PARAMS,
    "K2": K2_PARAMS,
    "K LEAGUE 2": K2_PARAMS,
    "韩K2联": K2_PARAMS,
    "BRA": BRA_PARAMS,
    "BRASILEIRAO": BRA_PARAMS,
    "巴西甲": BRA_PARAMS,
    "UCL": UCL_PARAMS,
    "CHAMPIONS LEAGUE": UCL_PARAMS,
    "欧冠": UCL_PARAMS,
    "NOR": NOR_PARAMS,
    "ELITESERIEN": NOR_PARAMS,
    "挪超": NOR_PARAMS,
    "SWE": SWE_PARAMS,
    "ALLSVENSKAN": SWE_PARAMS,
    "瑞典超": SWE_PARAMS,
    "FIN": FIN_PARAMS,
    "VEIKKAUSLIIGA": FIN_PARAMS,
    "芬超": FIN_PARAMS,
}


def get_league_params(league_code: str) -> LeagueParams:
    """按联赛代码获取参数，支持中英文"""
    if not league_code:
        return DEFAULT_PARAMS
    return LEAGUE_PARAMS_MAP.get(league_code.upper(), DEFAULT_PARAMS)
