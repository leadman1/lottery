"""
联赛预测参数选择器 v2.0
========================
为通用预测引擎提供联赛特化参数：
- 因子权重（不同联赛侧重不同因子）
- 主场优势系数
- 平局率基线
- 置信度门禁
- 推荐门槛

基于历史数据统计校准：
- K联赛: 客胜率41% > 主胜率29%，主场优势极弱
- 瑞超: 主胜率45%，主场优势显著
- 英超: 主胜率39%，主场优势中等
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
import json


@dataclass
class ValueBetRule:
    """价值投注规则配置"""
    direction: str              # 投注方向: home/draw/away
    min_odds: float             # 最低赔率
    max_odds: float             # 最高赔率
    min_deviation: float = 0.03  # 最小偏差门槛
    min_evidence: int = 30       # 最少验证样本
    enabled: bool = True         # 是否启用


@dataclass
class ColdSurpriseRule:
    """冷门发现规则配置"""
    favorite_odds_max: float      # 低赔方赔率上限
    upset_type: str              # 冷门类型: away_win/draw_win
    min_upset_rate: float = 0.20 # 最小冷门率
    min_evidence: int = 30       # 最少验证样本
    enabled: bool = True         # 是否启用


@dataclass
class OddsTrapRule:
    """赔率陷阱规则配置"""
    direction: str               # 陷阱方向
    odds_range: str              # 赔率区间描述
    min_odds: float             # 最低赔率
    max_odds: float             # 最高赔率
    max_actual_rate: float = 0.30  # 实际胜率上限（超过视为陷阱）
    enabled: bool = True         # 是否启用


@dataclass
class PredictionLeagueParams:
    """联赛预测参数 - 整合预测与冷门发现配置"""
    league_code: str
    league_name: str
    
    # ============ 三源融合权重（v3.0核心）============
    # 三源融合: P_final = 0.30×P_elo + 0.45×P_market + 0.25×P_poisson
    weight_elo: float = 0.30          # Elo基线概率权重
    weight_market: float = 0.45        # 市场赔率去水概率权重
    weight_poisson: float = 0.25       # 泊松分布概率权重

    # ============ 旧版六因子权重（保留，与 LeagueConfig DB 列 / get_weights 对齐）============
    # 注意：这些字段必须与数据库 LeagueConfig 表的列名保持一致，否则 _get_db_params
    # 构造 PredictionLeagueParams 时会抛出 TypeError 被 except 吞掉，导致整份 DB 配置失效。
    weight_odds: float = 0.20          # 赔率市场共识权重（旧）
    weight_form: float = 0.30          # 近况状态权重（旧）
    weight_h2h: float = 0.10           # 历史交锋权重（旧）
    weight_injury: float = 0.10        # 伤停影响权重（旧）
    weight_league: float = 0.05        # 联赛特性权重（旧）
    
    # ============ 修正因子（叠加层）============
    enable_h2h: bool = True            # 启用交锋修正
    enable_injury: bool = True         # 启用伤停修正
    weight_h2h_adj: float = 0.05       # 交锋修正权重（乘性修正系数）
    weight_injury_adj: float = 0.08    # 伤停修正权重（乘性修正系数）
    max_h2h_adjustment: float = 0.05   # 交锋最大调整幅度 ±5%
    max_injury_adjustment: float = 0.08  # 伤停最大调整幅度 ±8%
    
    # ============ 泊松降级策略 ============
    enable_poisson_fallback: bool = True  # 无泊松数据时用近况替代

    # ============ 历史规律（第四预测源）============
    enable_history_pattern: bool = True   # 启用历史规律预测源
    weight_history: float = 0.15          # 历史规律权重（启用时其余三源按比例缩放）
    
    # ============ 旧版因子权重（保留用于兼容）============
    # 以下权重在新版中仅用于计算各因子的原始概率，不参与最终融合
    legacy_weight_elo: float = 0.25       # ELO基础实力权重（旧）
    legacy_weight_odds: float = 0.20      # 赔率市场共识权重（旧）
    legacy_weight_form: float = 0.30      # 近况状态权重（旧）
    legacy_weight_h2h: float = 0.10       # 历史交锋权重（旧）
    legacy_weight_injury: float = 0.10    # 伤停影响权重（旧）
    legacy_weight_league: float = 0.05    # 联赛特性权重（旧）
    
    # ============ 主场优势 ============
    home_advantage: float = 1.10      # 主场优势系数（1.10 = +10%）
    home_win_baseline: float = 0.42   # 联赛主胜率基线
    away_win_baseline: float = 0.30   # 联赛客胜率基线
    draw_baseline: float = 0.28       # 联赛平局率基线
    
    # ============ 平局修正 ============
    draw_delta: float = 0.04          # 平局率修正δ
    draw_max: float = 0.35            # 平局率上限
    draw_min: float = 0.15            # 平局率下限
    
    # ============ 置信度门禁 ============
    confidence_threshold: float = 0.45    # 最低置信度门槛
    min_prob_diff: float = 0.08           # 最小概率差（推荐方向需领先第二名8%）
    strong_recommend_threshold: float = 0.55  # 强烈推荐概率门槛
    
    # ============ 价值发现（v3.0增强版）============
    # 偏差公式：deviation = model_prob - market_prob(隐含)
    discovery_threshold: float = 0.05     # 发现偏差门槛（5%）
    
    # VR门禁：VR = market_prob / model_prob，用于排除市场高估方向
    enable_vr_filter: bool = True         # 启用VR过滤
    vr_gate: float = 1.08                 # VR门禁阈值（市场概率/模型概率 ≥ 1.08 时排除）
    
    # EV计算：EV = model_prob × odds - 1
    enable_ev_filter: bool = True         # 启用EV过滤
    ev_min_threshold: float = 0.03        # 最低EV门槛（3%）
    ev_strong_threshold: float = 0.08     # 强价值EV门槛（8%）
    
    # 赔率范围限制
    value_odds_min: float = 1.80          # 价值投注最低赔率
    value_odds_max: float = 5.00          # 价值投注最高赔率（限制高赔率冷门）
    
    # ============ 泊松参数 ============
    poisson_lambda_cap: float = 2.5       # λ上界
    poisson_home_boost: float = 1.10      # 主场λ加成
    
    # ============ 近况参数 ============
    form_window: int = 5                  # 近况窗口（场）
    form_decay: float = 0.85              # 近况衰减系数
    form_away_discount: float = 0.90      # 客场得分折扣
    
    # ============ 冷门发现参数 ============
    value_bet_rules: List[ValueBetRule] = field(default_factory=list)
    cold_surprise_rules: List[ColdSurpriseRule] = field(default_factory=list)
    trap_rules: List[OddsTrapRule] = field(default_factory=list)
    
    # ============ 分析开关 ============
    enable_cold_surprise: bool = True     # 启用冷门发现
    enable_value_bet: bool = True         # 启用价值投注分析
    enable_trap_detection: bool = True    # 启用陷阱检测
    
    # ============ 冷门反向参数（v3.0 EV加权版本）============
    min_cold_prob: float = 0.20          # 冷门推荐最低概率
    min_cold_ev: float = 0.0             # 冷门推荐最低EV
    
    # ============ EV门禁参数（v3.0优化版）============
    min_ev_threshold: float = 0.0        # 最低EV门槛（通过门禁需要EV>此值）
    max_ev_threshold: float = 0.25       # 最高EV上限（避免过度追逐高赔率）
    min_confidence_threshold: float = 0.40  # 最低置信度门槛（通过门禁需要置信度>=此值）
    
    def get_three_source_weights(self) -> dict:
        """获取三源权重配置"""
        return {
            "elo": self.weight_elo,
            "market": self.weight_market,
            "poisson": self.weight_poisson,
            "history": self.weight_history if self.enable_history_pattern else 0.0,
            "total": self.weight_elo + self.weight_market + self.weight_poisson,
        }
    
    def get_adjustment_weights(self) -> dict:
        """获取修正因子权重配置"""
        return {
            "h2h": {
                "enabled": self.enable_h2h,
                "weight": self.weight_h2h_adj,
                "max_adjustment": self.max_h2h_adjustment,
            },
            "injury": {
                "enabled": self.enable_injury,
                "weight": self.weight_injury_adj,
                "max_adjustment": self.max_injury_adjustment,
            },
        }

    def get_value_judgment_config(self) -> dict:
        """获取价值判断配置（v3.0）"""
        return {
            "deviation": {
                "threshold": self.discovery_threshold,
            },
            "vr": {
                "enabled": self.enable_vr_filter,
                "gate": self.vr_gate,
            },
            "ev": {
                "enabled": self.enable_ev_filter,
                "min_threshold": self.ev_min_threshold,
                "strong_threshold": self.ev_strong_threshold,
            },
            "odds_range": {
                "min": self.value_odds_min,
                "max": self.value_odds_max,
            },
        }

    def get_value_bet_rules_json(self) -> List[Dict]:
        """获取价值投注规则JSON"""
        return [
            {
                "direction": r.direction,
                "min_odds": r.min_odds,
                "max_odds": r.max_odds,
                "min_deviation": r.min_deviation,
                "min_evidence": r.min_evidence,
                "enabled": r.enabled,
            }
            for r in self.value_bet_rules
        ]

    def get_cold_surprise_rules_json(self) -> List[Dict]:
        """获取冷门发现规则JSON"""
        return [
            {
                "favorite_odds_max": r.favorite_odds_max,
                "upset_type": r.upset_type,
                "min_upset_rate": r.min_upset_rate,
                "min_evidence": r.min_evidence,
                "enabled": r.enabled,
            }
            for r in self.cold_surprise_rules
        ]

    def get_trap_rules_json(self) -> List[Dict]:
        """获取陷阱检测规则JSON"""
        return [
            {
                "direction": r.direction,
                "odds_range": r.odds_range,
                "min_odds": r.min_odds,
                "max_odds": r.max_odds,
                "max_actual_rate": r.max_actual_rate,
                "enabled": r.enabled,
            }
            for r in self.trap_rules
        ]


# ============================================================
# 各联赛特化参数
# ============================================================

# K联赛1（韩国顶级联赛）- 主场优势全球最弱
# 2026赛季实际数据校准（123场）：主胜26.83% 平32.52% 客胜40.65% 场均2.33球
K1_PREDICT_PARAMS = PredictionLeagueParams(
    league_code="K1",
    league_name="K League 1",
    # ============ 三源融合权重（v3.0）============
    weight_elo=0.25, weight_market=0.40, weight_poisson=0.25,
    # ============ 修正因子 ============
    enable_h2h=True, enable_injury=True,
    weight_h2h_adj=0.08, weight_injury_adj=0.12,
    max_h2h_adjustment=0.06, max_injury_adjustment=0.10,
    enable_poisson_fallback=True,
    # ============ 主场优势 ============
    home_advantage=1.00, home_win_baseline=0.27, away_win_baseline=0.41,
    draw_baseline=0.325, draw_delta=0.08, draw_max=0.42, draw_min=0.22,
    confidence_threshold=0.50, min_prob_diff=0.10, strong_recommend_threshold=0.58,
    poisson_lambda_cap=2.68, poisson_home_boost=0.92,
    form_window=5, form_decay=0.80, form_away_discount=0.85,
    # ============ 价值发现（v3.0）============
    discovery_threshold=0.05,
    enable_vr_filter=True, vr_gate=1.10,     # K联赛VR门禁稍严
    enable_ev_filter=True,
    ev_min_threshold=0.03, ev_strong_threshold=0.08,
    value_odds_min=1.80, value_odds_max=6.00,  # K联赛客胜赔率较高
    # ============ K联赛冷门发现规则 ============
    value_bet_rules=[
        ValueBetRule(direction="away", min_odds=6.0, max_odds=15.0, min_deviation=0.03, min_evidence=100),
        ValueBetRule(direction="draw", min_odds=3.6, max_odds=8.0, min_deviation=0.02, min_evidence=50),
    ],
    cold_surprise_rules=[
        ColdSurpriseRule(favorite_odds_max=2.0, upset_type="away_win", min_upset_rate=0.15, min_evidence=100),
        ColdSurpriseRule(favorite_odds_max=3.5, upset_type="away_win", min_upset_rate=0.30, min_evidence=200),
    ],
    trap_rules=[
        OddsTrapRule(direction="draw", odds_range="2.8-3.2", min_odds=2.8, max_odds=3.2, max_actual_rate=0.28),
        OddsTrapRule(direction="home", odds_range="4.0-5.0", min_odds=4.0, max_odds=5.0, max_actual_rate=0.20),
    ],
)

# K联赛2（韩国次级联赛）
K2_PREDICT_PARAMS = PredictionLeagueParams(
    league_code="K2",
    league_name="K League 2",
    # ============ 三源融合权重 ============
    weight_elo=0.25,
    weight_market=0.40,
    weight_poisson=0.25,
    # ============ 修正因子 ============
    enable_h2h=True,
    enable_injury=True,
    weight_h2h_adj=0.06,
    weight_injury_adj=0.10,
    max_h2h_adjustment=0.04,
    max_injury_adjustment=0.08,
    enable_poisson_fallback=True,
    # ============ 主场优势 ============
    home_advantage=1.05,
    home_win_baseline=0.35,
    away_win_baseline=0.35,
    draw_baseline=0.30,
    draw_delta=0.05,
    draw_max=0.38,
    draw_min=0.18,
    confidence_threshold=0.48,
    min_prob_diff=0.09,
    strong_recommend_threshold=0.56,
    poisson_lambda_cap=2.5,
    poisson_home_boost=1.05,
    form_window=5,
    form_decay=0.82,
    form_away_discount=0.88,
)

# 瑞典超（主场优势显著）
SWE_PREDICT_PARAMS = PredictionLeagueParams(
    league_code="SWE",
    league_name="瑞典超",
    # ============ 三源融合权重 ============
    weight_elo=0.28,
    weight_market=0.42,
    weight_poisson=0.25,
    # ============ 修正因子 ============
    enable_h2h=True,
    enable_injury=True,
    weight_h2h_adj=0.05,
    weight_injury_adj=0.06,
    max_h2h_adjustment=0.03,
    max_injury_adjustment=0.06,
    enable_poisson_fallback=True,
    # ============ 主场优势（主胜率45%）============
    home_advantage=1.18,
    home_win_baseline=0.45,
    away_win_baseline=0.28,
    draw_baseline=0.27,
    draw_delta=0.04,
    draw_max=0.32,
    draw_min=0.15,
    confidence_threshold=0.42,
    min_prob_diff=0.07,
    strong_recommend_threshold=0.52,
    poisson_lambda_cap=2.8,
    poisson_home_boost=1.18,
    form_window=5,
    form_decay=0.85,
    form_away_discount=0.90,
    # ============ 瑞典超冷门发现规则 ============
    value_bet_rules=[
        ValueBetRule(direction="away", min_odds=5.0, max_odds=15.0, min_deviation=0.03, min_evidence=100),
        ValueBetRule(direction="draw", min_odds=3.2, max_odds=3.8, min_deviation=0.02, min_evidence=80),
    ],
    cold_surprise_rules=[
        ColdSurpriseRule(favorite_odds_max=1.8, upset_type="away_win", min_upset_rate=0.15, min_evidence=150),
        ColdSurpriseRule(favorite_odds_max=3.0, upset_type="away_win", min_upset_rate=0.25, min_evidence=200),
    ],
    trap_rules=[
        OddsTrapRule(direction="home", odds_range="1.5-1.8", min_odds=1.5, max_odds=1.8, max_actual_rate=0.70),
        OddsTrapRule(direction="draw", odds_range="2.8-3.2", min_odds=2.8, max_odds=3.2, max_actual_rate=0.30),
    ],
)

# 英超（主场优势中等，竞争激烈）
EPL_PREDICT_PARAMS = PredictionLeagueParams(
    league_code="EPL",
    league_name="英超",
    # ============ 三源融合权重 ============
    weight_elo=0.28, weight_market=0.42, weight_poisson=0.25,
    # ============ 修正因子 ============
    enable_h2h=True, enable_injury=True,
    weight_h2h_adj=0.08, weight_injury_adj=0.08,
    max_h2h_adjustment=0.05, max_injury_adjustment=0.08,
    enable_poisson_fallback=True,
    # ============ 主场优势 ============
    home_advantage=1.12, home_win_baseline=0.39, away_win_baseline=0.34,
    draw_baseline=0.27, draw_delta=0.04, draw_max=0.32, draw_min=0.15,
    confidence_threshold=0.45, min_prob_diff=0.08, strong_recommend_threshold=0.55,
    poisson_lambda_cap=2.5, poisson_home_boost=1.12,
    form_window=5, form_decay=0.85, form_away_discount=0.90,
    # ============ 价值发现（v3.0）============
    discovery_threshold=0.05, enable_vr_filter=True, vr_gate=1.08,
    enable_ev_filter=True, ev_min_threshold=0.03, ev_strong_threshold=0.08,
    value_odds_min=1.80, value_odds_max=5.00,
)

# 西甲
LALIGA_PREDICT_PARAMS = PredictionLeagueParams(
    league_code="LALIGA",
    league_name="西甲",
    weight_elo=0.28, weight_market=0.42, weight_poisson=0.25,
    enable_h2h=True, enable_injury=True,
    weight_h2h_adj=0.08, weight_injury_adj=0.08,
    max_h2h_adjustment=0.05, max_injury_adjustment=0.08,
    enable_poisson_fallback=True,
    home_advantage=1.15, home_win_baseline=0.43, away_win_baseline=0.30,
    draw_baseline=0.27, draw_delta=0.04, draw_max=0.33, draw_min=0.15,
    confidence_threshold=0.44, min_prob_diff=0.08, strong_recommend_threshold=0.54,
    poisson_lambda_cap=2.5, poisson_home_boost=1.15,
    form_window=5, form_decay=0.85, form_away_discount=0.90,
)

# 德甲
BUNDESLIGA_PREDICT_PARAMS = PredictionLeagueParams(
    league_code="BUNDESLIGA",
    league_name="德甲",
    weight_elo=0.28, weight_market=0.42, weight_poisson=0.25,
    enable_h2h=True, enable_injury=True,
    weight_h2h_adj=0.08, weight_injury_adj=0.08,
    max_h2h_adjustment=0.05, max_injury_adjustment=0.08,
    enable_poisson_fallback=True,
    home_advantage=1.14, home_win_baseline=0.42, away_win_baseline=0.32,
    draw_baseline=0.26, draw_delta=0.04, draw_max=0.32, draw_min=0.15,
    confidence_threshold=0.44, min_prob_diff=0.08, strong_recommend_threshold=0.54,
    poisson_lambda_cap=2.5, poisson_home_boost=1.14,
    form_window=5, form_decay=0.85, form_away_discount=0.90,
)

# 意甲
SERIEA_PREDICT_PARAMS = PredictionLeagueParams(
    league_code="SERIEA",
    league_name="意甲",
    weight_elo=0.28, weight_market=0.42, weight_poisson=0.25,
    enable_h2h=True, enable_injury=True,
    weight_h2h_adj=0.08, weight_injury_adj=0.08,
    max_h2h_adjustment=0.05, max_injury_adjustment=0.08,
    enable_poisson_fallback=True,
    home_advantage=1.13, home_win_baseline=0.41, away_win_baseline=0.31,
    draw_baseline=0.28, draw_delta=0.05, draw_max=0.34, draw_min=0.16,
    confidence_threshold=0.45, min_prob_diff=0.08, strong_recommend_threshold=0.55,
    poisson_lambda_cap=2.5, poisson_home_boost=1.13,
    form_window=5, form_decay=0.85, form_away_discount=0.90,
)

# 法甲
LIGUE1_PREDICT_PARAMS = PredictionLeagueParams(
    league_code="LIGUE1",
    league_name="法甲",
    weight_elo=0.28, weight_market=0.42, weight_poisson=0.25,
    enable_h2h=True, enable_injury=True,
    weight_h2h_adj=0.08, weight_injury_adj=0.08,
    max_h2h_adjustment=0.05, max_injury_adjustment=0.08,
    enable_poisson_fallback=True,
    home_advantage=1.12, home_win_baseline=0.40, away_win_baseline=0.32,
    draw_baseline=0.28, draw_delta=0.05, draw_max=0.34, draw_min=0.16,
    confidence_threshold=0.45, min_prob_diff=0.08, strong_recommend_threshold=0.55,
    poisson_lambda_cap=2.5, poisson_home_boost=1.12,
    form_window=5, form_decay=0.85, form_away_discount=0.90,
)

# 挪超（高进球联赛，主场优势显著）- 基于挪超v3.0框架回测校准
NOR_PREDICT_PARAMS = PredictionLeagueParams(
    league_code="NOR",
    league_name="挪超",
    # ============ 三源融合权重（v3.0挪超回测校准）============
    weight_elo=0.30, weight_market=0.45, weight_poisson=0.25,
    # ============ 修正因子 ============
    enable_h2h=True, enable_injury=True,
    weight_h2h_adj=0.05, weight_injury_adj=0.06,
    max_h2h_adjustment=0.03, max_injury_adjustment=0.06,
    enable_poisson_fallback=True,
    # ============ 主场优势 ============
    home_advantage=1.18, home_win_baseline=0.47, away_win_baseline=0.28,
    draw_baseline=0.19, draw_delta=0.02, draw_max=0.30, draw_min=0.14,
    confidence_threshold=0.43, min_prob_diff=0.07, strong_recommend_threshold=0.53,
    poisson_lambda_cap=3.2, poisson_home_boost=1.18,
    form_window=5, form_decay=0.85, form_away_discount=0.90,
    # ============ 价值发现（v3.0）============
    # 基于挪超v3.0回测数据：VR≥1.08排除后选模型最高方向，命中率35.7%
    discovery_threshold=0.05,      # 偏差门槛5%
    enable_vr_filter=True,        # 启用VR过滤
    vr_gate=1.08,                 # VR门禁1.08
    enable_ev_filter=True,         # 启用EV过滤
    ev_min_threshold=0.03,        # 最低EV门槛3%
    ev_strong_threshold=0.08,     # 强价值EV门槛8%
    value_odds_min=1.80, value_odds_max=5.00,
    # ============ 挪超冷门发现规则 ============
    value_bet_rules=[
        ValueBetRule(direction="away", min_odds=2.0, max_odds=3.0, min_deviation=0.01, min_evidence=100),
        ValueBetRule(direction="away", min_odds=3.0, max_odds=4.0, min_deviation=0.02, min_evidence=80),
    ],
    cold_surprise_rules=[
        ColdSurpriseRule(favorite_odds_max=2.0, upset_type="away_win", min_upset_rate=0.30, min_evidence=100),
        ColdSurpriseRule(favorite_odds_max=2.5, upset_type="away_win", min_upset_rate=0.35, min_evidence=150),
    ],
    trap_rules=[
        OddsTrapRule(direction="home", odds_range="4.0-5.0", min_odds=4.0, max_odds=5.0, max_actual_rate=0.22),
        OddsTrapRule(direction="home", odds_range="5.0+", min_odds=5.0, max_odds=15.0, max_actual_rate=0.18),
    ],
)

# 芬超
FIN_PREDICT_PARAMS = PredictionLeagueParams(
    league_code="FIN",
    league_name="芬超",
    weight_elo=0.28, weight_market=0.42, weight_poisson=0.25,
    enable_h2h=True, enable_injury=True,
    weight_h2h_adj=0.06, weight_injury_adj=0.06,
    max_h2h_adjustment=0.04, max_injury_adjustment=0.06,
    enable_poisson_fallback=True,
    home_advantage=1.12, home_win_baseline=0.40, away_win_baseline=0.32,
    draw_baseline=0.28, draw_delta=0.04, draw_max=0.33, draw_min=0.15,
    confidence_threshold=0.44, min_prob_diff=0.08, strong_recommend_threshold=0.54,
    poisson_lambda_cap=2.5, poisson_home_boost=1.12,
    form_window=5, form_decay=0.85, form_away_discount=0.90,
)

# 巴甲
BRA_PREDICT_PARAMS = PredictionLeagueParams(
    league_code="BRA",
    league_name="巴甲",
    weight_elo=0.28, weight_market=0.40, weight_poisson=0.25,
    enable_h2h=True, enable_injury=True,
    weight_h2h_adj=0.08, weight_injury_adj=0.08,
    max_h2h_adjustment=0.05, max_injury_adjustment=0.08,
    enable_poisson_fallback=True,
    home_advantage=1.14, home_win_baseline=0.43, away_win_baseline=0.29,
    draw_baseline=0.28, draw_delta=0.05, draw_max=0.34, draw_min=0.16,
    confidence_threshold=0.45, min_prob_diff=0.08, strong_recommend_threshold=0.55,
    poisson_lambda_cap=2.5, poisson_home_boost=1.14,
    form_window=5, form_decay=0.85, form_away_discount=0.90,
)

# 默认参数（未配置联赛使用）
DEFAULT_PREDICT_PARAMS = PredictionLeagueParams(
    league_code="DEFAULT",
    league_name="默认",
    weight_elo=0.30, weight_market=0.45, weight_poisson=0.25,
    enable_h2h=True, enable_injury=True,
    weight_h2h_adj=0.05, weight_injury_adj=0.08,
    max_h2h_adjustment=0.05, max_injury_adjustment=0.08,
    enable_poisson_fallback=True,
    home_advantage=1.10, home_win_baseline=0.42, away_win_baseline=0.30,
    draw_baseline=0.28, draw_delta=0.04, draw_max=0.35, draw_min=0.15,
    confidence_threshold=0.45, min_prob_diff=0.08, strong_recommend_threshold=0.55,
    poisson_lambda_cap=2.5, poisson_home_boost=1.10,
    form_window=5, form_decay=0.85, form_away_discount=0.90,
)


# ============================================================
# 联赛参数映射表（支持多种名称匹配）
# ============================================================

PREDICT_PARAMS_MAP = {
    # K联赛
    "K1": K1_PREDICT_PARAMS,
    "K LEAGUE 1": K1_PREDICT_PARAMS,
    "韩K联": K1_PREDICT_PARAMS,
    "韩职": K1_PREDICT_PARAMS,
    "K联赛": K1_PREDICT_PARAMS,
    "K2": K2_PREDICT_PARAMS,
    "K LEAGUE 2": K2_PREDICT_PARAMS,
    "韩K2联": K2_PREDICT_PARAMS,
    
    # 瑞典超
    "SWE": SWE_PREDICT_PARAMS,
    "ALLSVENSKAN": SWE_PREDICT_PARAMS,
    "瑞典超": SWE_PREDICT_PARAMS,
    
    # 英超
    "EPL": EPL_PREDICT_PARAMS,
    "PREMIER LEAGUE": EPL_PREDICT_PARAMS,
    "英超": EPL_PREDICT_PARAMS,
    
    # 西甲
    "LALIGA": LALIGA_PREDICT_PARAMS,
    "LA LIGA": LALIGA_PREDICT_PARAMS,
    "西甲": LALIGA_PREDICT_PARAMS,
    
    # 德甲
    "BUNDESLIGA": BUNDESLIGA_PREDICT_PARAMS,
    "德甲": BUNDESLIGA_PREDICT_PARAMS,
    
    # 意甲
    "SERIEA": SERIEA_PREDICT_PARAMS,
    "SERIE A": SERIEA_PREDICT_PARAMS,
    "意甲": SERIEA_PREDICT_PARAMS,
    
    # 法甲
    "LIGUE1": LIGUE1_PREDICT_PARAMS,
    "LIGUE 1": LIGUE1_PREDICT_PARAMS,
    "法甲": LIGUE1_PREDICT_PARAMS,
    
    # 挪超
    "NOR": NOR_PREDICT_PARAMS,
    "ELITESERIEN": NOR_PREDICT_PARAMS,
    "挪超": NOR_PREDICT_PARAMS,
    
    # 芬超
    "FIN": FIN_PREDICT_PARAMS,
    "VEIKKAUSLIIGA": FIN_PREDICT_PARAMS,
    "芬超": FIN_PREDICT_PARAMS,
    
    # 巴甲
    "BRA": BRA_PREDICT_PARAMS,
    "BRASILEIRAO": BRA_PREDICT_PARAMS,
    "巴甲": BRA_PREDICT_PARAMS,
    "巴西甲": BRA_PREDICT_PARAMS,
}


def get_predict_params(league: Optional[str]) -> PredictionLeagueParams:
    """
    根据联赛名称获取预测参数
    
    优先级：
    1. 数据库自定义配置（用户通过页面修改的）
    2. 代码预设参数
    3. 默认参数
    
    支持模糊匹配：
    - 精确匹配（如 "K1"）
    - 包含匹配（如 "瑞典超级联赛" 包含 "瑞典超"）
    """
    if not league:
        return _get_db_params("DEFAULT") or DEFAULT_PREDICT_PARAMS
    
    league_upper = league.upper()
    
    # 1. 优先从数据库获取自定义配置
    db_params = _get_db_params(league_upper)
    if db_params:
        return db_params
    
    # 2. 代码预设精确匹配
    if league_upper in PREDICT_PARAMS_MAP:
        return PREDICT_PARAMS_MAP[league_upper]
    
    # 3. 包含匹配
    for key, params in PREDICT_PARAMS_MAP.items():
        if key in league_upper or league_upper in key:
            # 检查这个联赛是否有数据库配置
            db_p = _get_db_params(key)
            if db_p:
                return db_p
            return params
    
    # 4. 中文匹配
    for key, params in PREDICT_PARAMS_MAP.items():
        if key in league:
            db_p = _get_db_params(key)
            if db_p:
                return db_p
            return params
    
    return _get_db_params("DEFAULT") or DEFAULT_PREDICT_PARAMS


# 数据库参数缓存（避免每次预测都查库）
_db_cache = {}
_db_cache_time = 0


def _get_db_params(league_code: str) -> Optional[PredictionLeagueParams]:
    """从数据库获取自定义联赛参数（带缓存）"""
    global _db_cache, _db_cache_time
    import time
    
    # 缓存60秒
    now = time.time()
    if now - _db_cache_time > 60:
        _db_cache = {}
        _db_cache_time = now
    
    if league_code in _db_cache:
        return _db_cache[league_code]
    
    try:
        from app.database import SessionLocal
        from app.models.league_config import LeagueConfig
        
        db = SessionLocal()
        config = db.query(LeagueConfig).filter(
            LeagueConfig.league_code == league_code
        ).first()
        db.close()
        
        if config:
            # 解析JSON格式的规则
            value_rules = []
            cold_rules = []
            trap_rules_list = []
            
            try:
                value_rules_data = json.loads(config.value_bet_rules) if config.value_bet_rules else []
                value_rules = [ValueBetRule(**r) for r in value_rules_data]
            except: pass
            
            try:
                cold_rules_data = json.loads(config.cold_surprise_rules) if config.cold_surprise_rules else []
                cold_rules = [ColdSurpriseRule(**r) for r in cold_rules_data]
            except: pass
            
            try:
                trap_data = json.loads(config.trap_rules) if config.trap_rules else []
                trap_rules_list = [OddsTrapRule(**r) for r in trap_data]
            except: pass
            
            params = PredictionLeagueParams(
                league_code=config.league_code,
                league_name=config.league_name,
                weight_elo=config.weight_elo,
                weight_odds=config.weight_odds,
                weight_form=config.weight_form,
                weight_h2h=config.weight_h2h,
                weight_injury=config.weight_injury,
                weight_league=config.weight_league,
                home_advantage=config.home_advantage,
                home_win_baseline=config.home_win_baseline,
                away_win_baseline=config.away_win_baseline,
                draw_baseline=config.draw_baseline,
                draw_delta=config.draw_delta,
                draw_max=config.draw_max,
                draw_min=config.draw_min,
                confidence_threshold=config.confidence_threshold,
                min_prob_diff=config.min_prob_diff,
                strong_recommend_threshold=config.strong_recommend_threshold,
                discovery_threshold=config.discovery_threshold,
                value_odds_min=config.value_odds_min,
                value_odds_max=config.value_odds_max,
                poisson_lambda_cap=config.poisson_lambda_cap,
                poisson_home_boost=config.poisson_home_boost,
                form_window=config.form_window,
                form_decay=config.form_decay,
                form_away_discount=config.form_away_discount,
                # 规则配置
                value_bet_rules=value_rules,
                cold_surprise_rules=cold_rules,
                trap_rules=trap_rules_list,
                enable_cold_surprise=bool(config.enable_cold_surprise),
                enable_value_bet=bool(config.enable_value_bet),
                enable_trap_detection=bool(config.enable_trap_detection),
            )
            _db_cache[league_code] = params
            return params
    except Exception:
        pass
    
    _db_cache[league_code] = None
    return None


def invalidate_cache():
    """清除参数缓存（修改配置后调用）"""
    global _db_cache, _db_cache_time
    _db_cache = {}
    _db_cache_time = 0


def get_weights(params: PredictionLeagueParams) -> dict:
    """获取因子权重字典"""
    return {
        "elo": params.weight_elo,
        "odds": params.weight_odds,
        "form": params.weight_form,
        "h2h": params.weight_h2h,
        "injury": params.weight_injury,
        "league": params.weight_league,
    }
