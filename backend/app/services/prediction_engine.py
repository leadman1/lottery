"""
足球比赛预测引擎 v3.0
====================
扩展三源融合预测模型（基于挪超v3.0框架）：
1. 三源融合：Elo(30%) + 市场赔率(45%) + 泊松分布(25%)
2. 叠加修正层：交锋因子、伤停因子（可选，乘性修正）
3. 泊松降级策略：无泊松数据时用近况替代
4. 联赛参数化：各联赛可独立配置权重和修正因子

v3.0更新：
- 基于挪超v3.0 D-G-H-F-S-X框架设计
- 三源独立概率融合（避免因子重叠）
- 乘性修正层（避免加性修正的顺序敏感问题）
- 支持泊松降级和联赛参数配置
"""

import math
import logging
from dataclasses import dataclass, field
from sqlalchemy.orm import Session
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models import Prediction

# 配置缓存
_CONFIG_CACHE = {}


def get_ev_config(db: Session = None, force_reload: bool = False) -> dict:
    """从数据库加载EV门禁配置
    
    Args:
        db: 数据库会话
        force_reload: 是否强制重新加载
    
    Returns:
        配置字典
    """
    global _CONFIG_CACHE
    
    if _CONFIG_CACHE and not force_reload:
        return _CONFIG_CACHE
    
    if db is None:
        # 使用默认配置
        return {
            'min_confidence_threshold': 0.40,
            'min_ev_threshold': 0.0,
            'max_ev_threshold': 0.25,
            'min_cold_prob': 0.20,
            'min_cold_ev': 0.0,
        }
    
    try:
        from app.database import engine
        conn = engine.connect()
        result = conn.execute("SELECT config_key, config_value FROM prediction_config")
        config = {}
        for row in result:
            key, value = row
            try:
                config[key] = float(value)
            except (ValueError, TypeError):
                config[key] = value
        conn.close()
        
        # 设置默认值
        config.setdefault('min_confidence_threshold', 0.40)
        config.setdefault('min_ev_threshold', 0.0)
        config.setdefault('max_ev_threshold', 0.25)
        config.setdefault('min_cold_prob', 0.20)
        config.setdefault('min_cold_ev', 0.0)
        
        _CONFIG_CACHE = config
        return config
    except Exception as e:
        logging.warning(f"加载EV配置失败，使用默认配置: {e}")
        return {
            'min_confidence_threshold': 0.40,
            'min_ev_threshold': 0.0,
            'max_ev_threshold': 0.25,
            'min_cold_prob': 0.20,
            'min_cold_ev': 0.0,
        }

from app.models.team import Team, Match
from app.models.odds import Odds, MatchFeature, HeadToHead, RecentForm, InjurySuspension, PredictionAnalysis
from app.services.prediction_league_params import get_predict_params, PredictionLeagueParams
from app.services.independent_elo import IndependentEloCalculator
import json
from datetime import datetime

logger = logging.getLogger(__name__)

MODEL_VERSION = "v3.0.0-three-source"


@dataclass
class FactorDetail:
    """各因子详情（v3.0三源融合）"""
    # 三源概率
    elo_prob: dict = field(default_factory=dict)       # Elo基线概率
    market_prob: dict = field(default_factory=dict)    # 市场赔率去水概率
    poisson_prob: dict = field(default_factory=dict)   # 泊松分布概率
    form_prob: dict = field(default_factory=dict)      # 近况概率（降级备选）
    history_prob: dict = field(default_factory=dict)   # 历史规律概率（第四源）
    
    # 修正因子
    h2h_prob: dict = field(default_factory=dict)       # 交锋概率
    injury_adj: dict = field(default_factory=dict)     # 伤停调整
    
    # 三源权重配置
    three_source_weights: dict = field(default_factory=dict)
    
    # 最终概率
    final_prob: dict = field(default_factory=dict)     # 融合后最终概率


@dataclass
class PredictionResult:
    """预测结果（v3.0三源融合 - EV加权版本）"""
    match_id: int
    home_win_prob: float
    draw_prob: float
    away_win_prob: float
    predicted_home_score: float
    predicted_away_score: float
    over_2_5_prob: float
    confidence: float
    recommendation: str
    value_bet: dict | None = None
    factors: FactorDetail = field(default_factory=FactorDetail)
    odds: dict = field(default_factory=dict)  # 赔率数据
    # v3.0新增字段
    league_params: str = ""           # 使用的联赛参数
    confidence_pass: bool = True      # 是否通过置信度门禁
    prob_diff: float = 0.0            # 推荐方向与第二名的概率差
    # EV相关字段（v3.0 EV加权版本）
    ev: float = 0.0                  # 期望值 EV = prob × odds - 1
    ev_pass: bool = False            # 是否通过EV门禁
    # 冷门发现相关字段
    cold_surprise: str | None = None  # 冷门发现信号
    trap_alert: str | None = None     # 赔率陷阱警告
    # 三源融合详情
    three_source_prob: dict = field(default_factory=dict)  # 三源融合前的概率
    adjustment_details: dict = field(default_factory=dict)  # 修正层详情
    poisson_available: bool = True    # 泊松数据是否可用
    # 决策仲裁层字段
    arbitration: dict = field(default_factory=dict)  # 决策仲裁结果
    multi_model: dict = field(default_factory=dict)  # 多模型验证结果
    # 历史规律（第四源）详情
    history_pattern: dict = field(default_factory=dict)  # 历史规律概率+样本数+来源


class PredictionEngine:
    """多因子预测引擎 v3.0 - 扩展三源融合框架"""

    def __init__(self, league: str = None):
        """初始化预测引擎，可指定联赛"""
        self.league = league
        self.params = get_predict_params(league)
    
    @property
    def weights(self) -> dict:
        """从联赛参数派生权重字典（兼容旧版接口）"""
        return {
            "elo": getattr(self.params, 'legacy_weight_elo', 0.25),
            "odds": getattr(self.params, 'legacy_weight_odds', 0.20),
            "form": getattr(self.params, 'legacy_weight_form', 0.30),
            "h2h": getattr(self.params, 'legacy_weight_h2h', 0.10),
            "injury": getattr(self.params, 'legacy_weight_injury', 0.10),
            "league": getattr(self.params, 'legacy_weight_league', 0.05),
        }

    def predict(self, match_id: int, db: Session, league: str = None) -> PredictionResult | None:
        """对指定比赛执行完整预测（v3.0三源融合框架）"""
        match = db.query(Match).filter(Match.id == match_id).first()
        if not match:
            return None

        home_team = db.query(Team).filter(Team.id == match.home_team_id).first()
        away_team = db.query(Team).filter(Team.id == match.away_team_id).first()
        if not home_team or not away_team:
            return None

        # 获取联赛参数
        match_league = league or match.league or ""
        self.params = get_predict_params(match_league)

        factors = FactorDetail()
        factors.three_source_weights = self.params.get_three_source_weights()
        value_bet = None  # 初始化，避免 UnboundLocalError

        # ============ 第一步：三源概率计算 ============
        
        # 1. P_elo - Elo基线概率
        elo_prob = self._calc_elo_prob(home_team, away_team)
        factors.elo_prob = elo_prob

        # 2. P_market - 市场赔率去水概率
        odds = db.query(Odds).filter(Odds.match_id == match_id).first()
        market_prob = self._calc_odds_prob(odds) if odds else elo_prob.copy()
        factors.market_prob = market_prob

        # 3. P_poisson - 泊松分布概率（支持降级）
        poisson_available = False
        poisson_prob = None
        form_prob = self._calc_form_prob(match_id, db, home_team.name, away_team.name)
        factors.form_prob = form_prob
        
        # 尝试计算泊松概率
        poisson_prob = self._calc_poisson_prob(match_id, db, home_team, away_team)
        if poisson_prob:
            poisson_available = True
            factors.poisson_prob = poisson_prob
        elif self.params.enable_poisson_fallback:
            # 泊松降级：用近况概率替代
            poisson_prob = form_prob.copy()
            factors.poisson_prob = poisson_prob
            logger.info(f"Match {match_id}: Poisson fallback to form_prob")
        else:
            poisson_prob = elo_prob.copy()  # 最后备选
            factors.poisson_prob = poisson_prob

        # 4. H2H交锋概率（修正层）
        h2h_prob = self._calc_h2h_prob(match_id, db)
        factors.h2h_prob = h2h_prob

        # 5. 伤停调整（修正层）
        injury_adj = self._calc_injury_adjustment(match_id, db)
        factors.injury_adj = injury_adj

        # 6. P_history - 历史规律概率（第四预测源，支持降级）
        history_prob = None
        if getattr(self.params, 'enable_history_pattern', True) and odds:
            try:
                from app.services.history_pattern import get_match_pattern
                history_prob = get_match_pattern(
                    match_league,
                    home_team.name,
                    away_team.name,
                    odds.home_win,
                    odds.draw,
                    odds.away_win,
                )
                if history_prob:
                    factors.history_prob = history_prob
                    logger.info(
                        f"Match {match_id}: 历史规律源启用 "
                        f"样本={history_prob.get('sample_count')} 来源={history_prob.get('source')}"
                    )
            except Exception as e:
                logger.warning(f"Match {match_id}: 历史规律源计算失败，已降级: {e}")
                history_prob = None

        # ============ 第二步：四源融合（历史规律不可用时自动回落三源）============
        three_source_prob = self._three_source_fusion(
            elo_prob, market_prob, poisson_prob, history_prob
        )

        # ============ 第三步：乘性修正层 ============
        final_prob, adjustment_details = self._apply_adjustments(
            three_source_prob, h2h_prob, injury_adj
        )

        # ============ 第四步：后续处理 ============
        
        # 泊松比分预测
        home_goals, away_goals = self._predict_goals(match_id, db, home_team, away_team, final_prob)

        # 大小球概率
        over_2_5 = self._calc_over_2_5(home_goals, away_goals)
        
        # ============ 第四步半：决策仲裁层（L17）============
        # 多模型验证
        multi_model = self._multi_model_validation(
            elo_prob, market_prob, 
            poisson_prob if poisson_prob else form_prob,
            form_prob
        )
        
        # 冷门评分（需要Elo差）
        elo_diff = (home_team.elo_rating or 1500) - (away_team.elo_rating or 1500)
        cold_surprise = self._calc_cold_surprise_score(
            elo_prob, market_prob, elo_diff, injury_adj, None
        )
        
        # 决策仲裁（EV加权版本）
        arbitration = self._decision_arbitration(
            three_source_prob=final_prob,
            market_prob=market_prob,
            elo_prob=elo_prob,
            form_prob=form_prob,
            poisson_prob=poisson_prob if poisson_prob else form_prob,
            value_bet_result=value_bet if isinstance(value_bet, dict) else None,
            cold_surprise=cold_surprise,
            multi_model=multi_model,
            injury_adj=injury_adj,
            odds=odds,
        )
        
        # 决策仲裁决定最终方向和置信度
        final_direction = arbitration.get("final_direction", "home")
        arb_confidence = arbitration.get("confidence", 0.5)
        prob_diff = arbitration.get("prob_diff", 0.1)
        final_ev = arbitration.get("ev", 0.0)
        ev_pass = arbitration.get("ev_pass", False)

        # 置信度（使用仲裁置信度）
        confidence = arb_confidence
        
        # 置信度门禁检查（EV版本：置信度>50% 且 EV>0）
        confidence_pass = self._check_confidence_gate_v2(confidence, final_ev)
        
        # 推荐（基于决策仲裁结果）
        recommendation = self._get_recommendation_from_arbitration(
            final_prob, arbitration, confidence, prob_diff, confidence_pass
        )

        # 价值投注检测
        value_bet = self._detect_value_bet(final_prob, odds, market_prob)
        
        # 冷门发现检测
        cold_surprise = self._detect_cold_surprise(final_prob, odds) if self.params.enable_cold_surprise else None
        
        # 赔率陷阱检测
        trap_alert = self._detect_trap_alert(odds) if self.params.enable_trap_detection else None

        # 提取赔率数据
        odds_data = {}
        if odds:
            odds_data = {
                "home_win": odds.home_win,
                "draw": odds.draw,
                "away_win": odds.away_win,
                "handicap_home_win": odds.handicap_home,
                "handicap_draw": odds.handicap_draw,
                "handicap_away_win": odds.handicap_away,
                "handicap": odds.handicap,
            }

        factors.final_prob = final_prob

        result = PredictionResult(
            match_id=match_id,
            home_win_prob=round(final_prob["home"], 4),
            draw_prob=round(final_prob["draw"], 4),
            away_win_prob=round(final_prob["away"], 4),
            predicted_home_score=round(home_goals, 2),
            predicted_away_score=round(away_goals, 2),
            over_2_5_prob=round(over_2_5, 4),
            confidence=round(confidence, 4),
            recommendation=recommendation,
            value_bet=value_bet,
            factors=factors,
            odds=odds_data,
            league_params=self.params.league_code,
            confidence_pass=confidence_pass,
            prob_diff=round(prob_diff, 4),
            ev=round(final_ev, 4),
            ev_pass=ev_pass,
            cold_surprise=cold_surprise,
            trap_alert=trap_alert,
            three_source_prob=three_source_prob,
            adjustment_details=adjustment_details,
            poisson_available=poisson_available,
            arbitration=arbitration,
            multi_model=multi_model,
            history_pattern=history_prob or {},
        )

        # 保存预测分析记录
        self._save_prediction_analysis(
            db=db,
            match_id=match_id,
            home_team=home_team,
            away_team=away_team,
            elo_prob=elo_prob,
            odds=odds,
            form_prob=form_prob,
            h2h_prob=h2h_prob,
            injury_adj=injury_adj,
            final_prob=final_prob,
            confidence=confidence,
            prob_diff=prob_diff,
            recommendation=recommendation,
            confidence_pass=confidence_pass,
            value_bet=value_bet,
            home_goals=home_goals,
            away_goals=away_goals,
            over_2_5=over_2_5,
            match=match,
            three_source_prob=three_source_prob,
            adjustment_details=adjustment_details,
        )

        return result

    def _three_source_fusion(
        self,
        elo_prob: dict,
        market_prob: dict,
        poisson_prob: dict,
        history_prob: dict = None,
    ) -> dict:
        """
        四源融合（v3.1：三源 + 历史规律）
        P_final = w_elo × P_elo + w_market × P_market + w_poisson × P_poisson (+ w_history × P_history)
        历史规律可用时，其余三源权重按比例缩放至 (1 - w_history)，保持联赛参数比例不变；
        历史规律不可用时自动回落原三源权重。
        """
        w = self.params

        w_hist = getattr(w, 'weight_history', 0.15)
        use_history = bool(history_prob) and getattr(w, 'enable_history_pattern', True)
        if use_history:
            scale = 1.0 - w_hist
            w_elo, w_market, w_poisson = (
                w.weight_elo * scale,
                w.weight_market * scale,
                w.weight_poisson * scale,
            )
        else:
            w_elo, w_market, w_poisson, w_hist = (
                w.weight_elo, w.weight_market, w.weight_poisson, 0.0,
            )

        def _hist(key: str) -> float:
            return history_prob.get(key, 1 / 3) if use_history else 0.0

        home = (
            elo_prob["home"] * w_elo +
            market_prob["home"] * w_market +
            poisson_prob["home"] * w_poisson +
            _hist("home") * w_hist
        )
        draw = (
            elo_prob["draw"] * w_elo +
            market_prob["draw"] * w_market +
            poisson_prob["draw"] * w_poisson +
            _hist("draw") * w_hist
        )
        away = (
            elo_prob["away"] * w_elo +
            market_prob["away"] * w_market +
            poisson_prob["away"] * w_poisson +
            _hist("away") * w_hist
        )
        
        # 归一化
        total = home + draw + away
        if total > 0:
            home /= total
            draw /= total
            away /= total
        else:
            # 兜底
            home, draw, away = 0.4, 0.3, 0.3
        
        return {"home": home, "draw": draw, "away": away}

    def _multi_model_validation(
        self,
        elo_prob: dict,
        market_prob: dict,
        poisson_prob: dict,
        form_prob: dict,
    ) -> dict:
        """
        多模型交叉验证（v3.0 L15层）
        
        整合4个模型的胜平负方向判断：
        - M1: 泊松分布
        - M2: Elo基线
        - M3: 市场赔率
        - M4: 近期状态
        
        Returns:
            一致性验证结果，包含方向一致性和置信度评级
        """
        from collections import Counter
        
        # 各模型的方向判断
        models = {
            "M1_poisson": poisson_prob,
            "M2_elo": elo_prob,
            "M3_market": market_prob,
            "M4_form": form_prob,
        }
        
        # 计算各模型的方向（概率最高的）
        directions = {}
        for name, prob in models.items():
            directions[name] = max(prob, key=prob.get)
        
        # 一致性统计
        direction_counts = Counter(directions.values())
        most_common_dir, count = direction_counts.most_common(1)[0]
        total_models = len(models)
        consistency = count / total_models
        
        # 置信度评级（基于挪超回测数据）
        if count == 4:
            signal_level = "⭐⭐⭐⭐⭐"  # 最强信号
            hit_rate_estimate = 0.66  # 4/4=66.0%命中率
        elif count == 3:
            signal_level = "⭐⭐⭐"  # 强信号
            hit_rate_estimate = 0.59  # 3/4=59.1%命中率
        elif count == 2:
            signal_level = "⭐⭐"  # 中等信号
            hit_rate_estimate = 0.45
        else:
            signal_level = "⭐"  # 低信号
            hit_rate_estimate = 0.33
        
        return {
            "directions": directions,
            "consistency": consistency,
            "agreement_count": count,
            "total_models": total_models,
            "best_direction": most_common_dir,
            "direction_distribution": dict(direction_counts),
            "signal_level": signal_level,
            "hit_rate_estimate": hit_rate_estimate,
        }

    def _calc_cold_surprise_score(
        self,
        elo_prob: dict,
        market_prob: dict,
        elo_diff: float,
        injury_adj: dict = None,
        h2h_records: list = None,
    ) -> dict:
        """
        冷门概率评分（v3.0 L16层）
        
        评估冷门风险，热门方Elo更高的一方
        
        Args:
            elo_prob: Elo基线概率
            market_prob: 市场概率
            elo_diff: Elo差（主-客）
            injury_adj: 伤停调整
            h2h_records: 交锋记录
        
        Returns:
            冷门评分结果，包含总分和触发状态
        """
        params = self.params
        
        # 热门方判定：Elo差>30时Elo高者为热门，否则主场为热门
        if elo_diff > 30:
            favorite = "home"
        elif elo_diff < -30:
            favorite = "away"
        else:
            favorite = "home"  # 默认主场
        
        cold_score = 0.0
        factors = {}
        
        # S1: Elo差评分（热门方优势越明显冷门概率越低）
        abs_elo_diff = abs(elo_diff)
        if abs_elo_diff < 50:
            s1 = 0
        elif abs_elo_diff < 100:
            s1 = 1
        else:
            s1 = 2
        cold_score += s1
        factors["S1_elo_diff"] = {"score": s1, "max": 2}
        
        # S2: 核心伤缺评分（仅当热门方有核心缺阵时计分）
        if injury_adj:
            fav_injuries = injury_adj.get(f"{favorite}_count", 0)
            if favorite == "home":
                underdog_injuries = injury_adj.get("away_count", 0)
            else:
                underdog_injuries = injury_adj.get("home_count", 0)
            
            if fav_injuries >= 2:
                s2 = 2
            elif fav_injuries == 1:
                s2 = 1
            else:
                s2 = 0
            
            # 如果受让方伤停反而更多，冷门概率降低
            if underdog_injuries > fav_injuries:
                s2 = max(0, s2 - 1)
            
            cold_score += s2
            factors["S2_injury"] = {"score": s2, "max": 2, "fav_count": fav_injuries}
        
        # S3: 战术克制/场地因素（简化版）
        s3 = 0
        factors["S3_surface"] = {"score": s3, "max": 1.5}
        cold_score += s3
        
        # S4: 赔率背离（热门方赔率上升=冷门信号）
        favorite_prob = elo_prob.get(favorite, 0.5)
        market_fav_prob = market_prob.get(favorite, 0.5)
        if market_fav_prob < favorite_prob * 0.9:  # 市场比模型更不看好热门方
            s4 = 1.5
        elif market_fav_prob < favorite_prob * 0.95:
            s4 = 0.5
        else:
            s4 = 0
        cold_score += s4
        factors["S4_odds_divergence"] = {"score": s4, "max": 1.5}
        
        # S5: 历史交锋（受让方H2H占优=冷门信号）
        s5 = 0
        if h2h_records:
            underdog = "away" if favorite == "home" else "home"
            underdog_wins = sum(1 for r in h2h_records 
                               if (underdog == "home" and r.get("result") == "home") or
                                  (underdog == "away" and r.get("result") == "away"))
            if len(h2h_records) >= 3 and underdog_wins / len(h2h_records) >= 0.4:
                s5 = 1
        cold_score += s5
        factors["S5_h2h"] = {"score": s5, "max": 1}
        
        # 冷门方向
        cold_direction = "away" if favorite == "home" else "home"
        
        # 触发判断
        cold_threshold = params.cold_threshold if hasattr(params, 'cold_threshold') else 5.0
        strong_cold_threshold = 7.0
        
        is_cold = cold_score >= cold_threshold
        is_strong_cold = cold_score >= strong_cold_threshold
        
        return {
            "cold_score": round(cold_score, 1),
            "cold_threshold": cold_threshold,
            "strong_cold_threshold": strong_cold_threshold,
            "favorite": favorite,
            "cold_direction": cold_direction,
            "is_cold": is_cold,
            "is_strong_cold": is_strong_cold,
            "factors": factors,
        }

    def _decision_arbitration(
        self,
        three_source_prob: dict,
        market_prob: dict,
        elo_prob: dict,
        form_prob: dict,
        poisson_prob: dict,
        value_bet_result: dict,
        cold_surprise: dict,
        multi_model: dict,
        injury_adj: dict = None,
        odds: "Odds" = None,
    ) -> dict:
        """
        决策仲裁层（v3.0 L17层）- EV加权版本
        
        核心逻辑：
        - 置信度 = 模型概率 × EV系数
        - EV系数 = 1 + max(0, EV)（EV>0时加分）
        - EV门禁：置信度>50% 且 EV>0 才推荐
        - 冷门反向：冷门方向EV>0且概率>25%时推荐冷门
        
        Args:
            three_source_prob: 三源融合后的概率
            market_prob: 市场概率
            elo_prob: Elo基线概率
            form_prob: 近况概率
            poisson_prob: 泊松概率
            value_bet_result: 价值判断结果
            cold_surprise: 冷门评分结果
            multi_model: 多模型验证结果
            injury_adj: 伤停调整
            odds: 赔率数据
        
        Returns:
            最终决策结果，包含推荐方向和仲裁路径
        """
        arbitration_path = []
        final_direction = None
        confidence = 0.5
        confidence_reason = ""
        final_ev = 0.0
        
        # 暂定方向：基于三源融合概率
        base_direction = max(three_source_prob, key=three_source_prob.get)
        base_prob = three_source_prob[base_direction]
        
        # ============ 计算EV ============
        config = get_ev_config()
        
        def calc_ev(direction: str, prob: float, odds_val: float) -> float:
            """计算EV = prob × odds - 1"""
            if not odds_val or odds_val <= 0:
                return -1.0
            return prob * odds_val - 1
        
        def get_direction_odds(direction: str) -> float:
            """获取指定方向的赔率"""
            if not odds:
                return 2.0  # 默认赔率
            if direction == "home":
                return odds.home_win or 2.0
            elif direction == "draw":
                return odds.draw or 2.0
            elif direction == "away":
                return odds.away_win or 2.0
            return 2.0
        
        # 计算各方向的EV
        direction_evs = {}
        for dir_key in ["home", "draw", "away"]:
            p = three_source_prob.get(dir_key, 0)
            o = get_direction_odds(dir_key)
            direction_evs[dir_key] = calc_ev(dir_key, p, o)
        
        # ============ P3: 冷门加权检查（不反向，降低置信度）============
        cold_warning = None
        if cold_surprise and (cold_surprise.get("is_strong_cold") or cold_surprise.get("is_cold")):
            cold_dir = cold_surprise.get("cold_direction")
            if cold_dir:
                cold_prob = three_source_prob.get(cold_dir, 0)
                cold_odds = get_direction_odds(cold_dir)
                cold_ev = calc_ev(cold_dir, cold_prob, cold_odds)
                
                # 冷门加权：冷门EV>0时降低主方向置信度
                min_cold_prob = config.get('min_cold_prob', 0.20)
                min_cold_ev = config.get('min_cold_ev', 0.0)
                
                if cold_ev > min_cold_ev and cold_prob >= min_cold_prob:
                    # 冷门有价值，降低主方向置信度
                    cold_warning = {
                        "direction": cold_dir,
                        "ev": cold_ev,
                        "prob": cold_prob,
                        "penalty": 0.1,  # 置信度惩罚10%
                    }
                    arbitration_path.append({
                        "step": "P3_cold_weight",
                        "reason": f"冷门信号: {cold_dir}方向EV={cold_ev:.2%}, 置信度降10%",
                        "direction": base_direction,
                        "cold_ev": cold_ev,
                    })
                else:
                    arbitration_path.append({
                        "step": "P3_cold_weak",
                        "reason": f"冷门EV={cold_ev:.2%}不足",
                        "direction": base_direction,
                    })
        
        # ============ 选择最终方向（基于概率最高）+ 冷门加权置信度 ============
        # 选择EV最优的方向（而非概率最高）
        best_ev_direction = max(direction_evs, key=direction_evs.get)
        best_ev = direction_evs[best_ev_direction]
        best_prob = three_source_prob[best_ev_direction]
        
        # 计算EV加权置信度：置信度 = 概率 × (1 + EV)
        if best_ev > 0:
            confidence = min(best_prob * (1 + best_ev), 1.0)
        else:
            # EV<0时，置信度只基于概率（不加分）
            confidence = best_prob
        
        # 冷门加权：降低置信度
        if cold_warning:
            confidence = confidence * (1 - cold_warning["penalty"])
        
        final_direction = best_ev_direction
        final_ev = best_ev
        confidence_reason = f"EV加权: 概率{best_prob:.0%}×EV{best_ev:.1%}"
        if cold_warning:
            confidence_reason += f", 冷门惩罚-{cold_warning['penalty']*100:.0f}%"
        
        arbitration_path.append({
            "step": "ev_weighted",
            "reason": confidence_reason,
            "direction": final_direction,
            "ev": final_ev,
            "cold_warning": cold_warning,
        })
        
        # 计算概率差
        probs = [three_source_prob["home"], three_source_prob["draw"], three_source_prob["away"]]
        probs_sorted = sorted(probs, reverse=True)
        prob_diff = probs_sorted[0] - probs_sorted[1] if len(probs_sorted) > 1 else 0
        
        # EV门禁检查（使用数据库配置）
        min_ev = config.get('min_ev_threshold', 0.0)
        max_ev = config.get('max_ev_threshold', 0.25)
        min_conf = config.get('min_confidence_threshold', 0.40)
        ev_pass = (confidence >= min_conf and final_ev > min_ev and final_ev < max_ev)
        
        return {
            "final_direction": final_direction,
            "final_prob": three_source_prob.get(final_direction, 0),
            "confidence": confidence,
            "confidence_reason": confidence_reason,
            "prob_diff": prob_diff,
            "ev": final_ev,
            "ev_pass": ev_pass,
            "arbitration_path": arbitration_path,
            "cold_surprise": cold_surprise,
            "multi_model": multi_model,
            "value_bet": value_bet_result,
            "direction_evs": direction_evs,
        }

    def _apply_adjustments(
        self, 
        base_prob: dict, 
        h2h_prob: dict, 
        injury_adj: dict
    ) -> tuple[dict, dict]:
        """
        乘性修正层（v3.0核心）
        使用乘性修正而非加性修正，避免顺序敏感问题
        
        Returns:
            (修正后概率, 修正详情)
        """
        w = self.params
        details = {}
        
        # 复制基础概率
        adjusted = base_prob.copy()
        
        # ============ 交锋修正（可选）============
        if w.enable_h2h and h2h_prob:
            # 计算交锋因子：交锋结果与基础概率的偏离
            h2h_diff_home = h2h_prob["home"] - base_prob["home"]
            h2h_diff_away = h2h_prob["away"] - base_prob["away"]
            
            # 限制调整幅度
            h2h_diff_home = max(-w.max_h2h_adjustment, min(w.max_h2h_adjustment, h2h_diff_home))
            h2h_diff_away = max(-w.max_h2h_adjustment, min(w.max_h2h_adjustment, h2h_diff_away))
            
            # 乘性修正：factor = 1 + diff × weight
            h2h_mult_home = 1 + h2h_diff_home * w.weight_h2h_adj
            h2h_mult_away = 1 + h2h_diff_away * w.weight_h2h_adj
            h2h_mult_draw = 1 + (h2h_prob["draw"] - base_prob["draw"]) * w.weight_h2h_adj * 0.5
            
            adjusted["home"] *= h2h_mult_home
            adjusted["away"] *= h2h_mult_away
            adjusted["draw"] *= h2h_mult_draw
            
            details["h2h"] = {
                "enabled": True,
                "mult_home": round(h2h_mult_home, 4),
                "mult_away": round(h2h_mult_away, 4),
                "diff_home": round(h2h_diff_home, 4),
            }
        else:
            details["h2h"] = {"enabled": False}
        
        # ============ 伤停修正（可选）============
        if w.enable_injury and injury_adj:
            # 伤停导致胜率下降（乘性）
            home_injury_factor = 1 + injury_adj.get("home_penalty", 0)
            away_injury_factor = 1 + injury_adj.get("away_penalty", 0)
            
            # 限制调整幅度
            home_injury_factor = max(1 - w.max_injury_adjustment, 
                                     min(1 + w.max_injury_adjustment, home_injury_factor))
            away_injury_factor = max(1 - w.max_injury_adjustment, 
                                     min(1 + w.max_injury_adjustment, away_injury_factor))
            
            # 乘性修正
            adjusted["home"] *= home_injury_factor
            adjusted["away"] *= away_injury_factor
            # 伤停增加平局概率
            injury_sum = abs(injury_adj.get("home_penalty", 0)) + abs(injury_adj.get("away_penalty", 0))
            draw_injury_factor = 1 + injury_sum * w.weight_injury_adj * 0.5
            adjusted["draw"] *= draw_injury_factor
            
            details["injury"] = {
                "enabled": True,
                "home_factor": round(home_injury_factor, 4),
                "away_factor": round(away_injury_factor, 4),
                "home_count": injury_adj.get("home_count", 0),
                "away_count": injury_adj.get("away_count", 0),
            }
        else:
            details["injury"] = {"enabled": False}
        
        # ============ 归一化 ============
        total = adjusted["home"] + adjusted["draw"] + adjusted["away"]
        if total > 0:
            adjusted["home"] /= total
            adjusted["draw"] /= total
            adjusted["away"] /= total
        
        # 确保概率合法
        adjusted["home"] = max(0.05, min(0.90, adjusted["home"]))
        adjusted["draw"] = max(0.05, min(0.60, adjusted["draw"]))
        adjusted["away"] = max(0.05, min(0.90, adjusted["away"]))
        
        # 最终归一化
        total = adjusted["home"] + adjusted["draw"] + adjusted["away"]
        adjusted["home"] /= total
        adjusted["draw"] /= total
        adjusted["away"] /= total
        
        return adjusted, details

    def _calc_poisson_prob(
        self, 
        match_id: int, 
        db: Session, 
        home_team: Team, 
        away_team: Team
    ) -> dict | None:
        """
        计算泊松分布的胜平负概率
        如果无法计算（如缺少数据），返回None触发降级策略
        """
        try:
            # 获取比赛特征（包含进失球数据）
            features = db.query(MatchFeature).filter(
                MatchFeature.match_id == match_id
            ).first()
            
            if not features:
                return None
            
            # 计算预期进球λ
            lambda_home = features.avg_home_goals or (self.params.poisson_lambda_cap * 0.45)
            lambda_away = features.avg_away_goals or (self.params.poisson_lambda_cap * 0.35)
            
            # 应用主场加成
            lambda_home *= self.params.poisson_home_boost
            
            # 应用λ上限
            lambda_home = min(lambda_home, self.params.poisson_lambda_cap)
            lambda_away = min(lambda_away, self.params.poisson_lambda_cap * 0.8)
            
            # 计算泊松概率
            def poisson_prob(lam, k):
                """泊松概率 P(X=k) = λ^k * e^(-λ) / k!"""
                return (lam ** k) * math.exp(-lam) / math.factorial(k)
            
            # 计算胜平负概率
            p_home = 0.0
            p_draw = 0.0
            p_away = 0.0
            
            # 遍历合理的比分范围
            for h in range(0, 6):  # 主队进球0-5
                for a in range(0, 6):  # 客队进球0-5
                    p_score = poisson_prob(lambda_home, h) * poisson_prob(lambda_away, a)
                    if h > a:
                        p_home += p_score
                    elif h == a:
                        p_draw += p_score
                    else:
                        p_away += p_score
            
            # 归一化（确保概率和为1）
            total = p_home + p_draw + p_away
            if total > 0:
                return {
                    "home": p_home / total,
                    "draw": p_draw / total,
                    "away": p_away / total,
                }
            
            return None
            
        except Exception as e:
            logger.debug(f"Poisson calculation failed: {e}")
            return None

    def _calc_confidence_v3(self, final_prob: dict, market_prob: dict) -> tuple[float, float]:
        """
        v3.0 置信度计算
        基于三源融合概率与市场概率的一致性
        """
        # 计算概率方向的一致性
        final_direction = max(final_prob, key=final_prob.get)
        market_direction = max(market_prob, key=market_prob.get)
        
        # 一致性得分
        consistency = 1.0 if final_direction == market_direction else 0.5
        
        # 计算概率差
        probs = [final_prob["home"], final_prob["draw"], final_prob["away"]]
        probs_sorted = sorted(probs, reverse=True)
        prob_diff = probs_sorted[0] - probs_sorted[1] if len(probs_sorted) > 1 else 0
        
        # 综合置信度
        confidence = (consistency * 0.4 + 
                     prob_diff * 0.4 + 
                     min(probs_sorted[0], 0.7) / 0.7 * 0.2)
        
        return confidence, prob_diff

    def _calc_elo_prob(self, home: Team, away: Team) -> dict:
        """
        ELO评分 → 胜平负概率
        
        优先使用独立Elo系统的评分，如果没有则使用Team.elo_rating
        v3.0使用联赛主场优势参数
        """
        # 尝试使用独立Elo系统
        league_code = getattr(home, 'league', None) or 'DEFAULT'
        independent_elo = None
        
        try:
            independent_elo = IndependentEloCalculator(self.db, league_code)
            elo_result = independent_elo.calculate_elo_prob(home.name, away.name)
            
            # 如果独立Elo有数据，使用它
            if elo_result and sum(elo_result.values()) > 0:
                return elo_result
        except Exception as e:
            logger.debug(f"独立Elo计算失败，回退到Team.elo_rating: {e}")
        
        # 回退：使用Team.elo_rating
        home_elo = home.elo_rating or 1500
        away_elo = away.elo_rating or 1500
        
        # 使用联赛特化主场优势系数
        home_adv = self.params.home_advantage

        # 主场优势加成
        effective_home = home_elo * home_adv
        diff = effective_home - away_elo

        # ELO期望胜率
        expected_home = 1.0 / (1.0 + 10 ** (-diff / 400))

        # 平局概率估算（使用联赛平局率基线）
        draw_base = self.params.draw_baseline + self.params.draw_delta * math.exp(-abs(diff) / 200)
        draw_prob = max(self.params.draw_min, min(draw_base, self.params.draw_max))

        # 分配剩余概率
        remaining = 1.0 - draw_prob
        home_prob = expected_home * remaining
        away_prob = (1 - expected_home) * remaining

        return {"home": home_prob, "draw": draw_prob, "away": away_prob}

    def _calc_odds_prob(self, odds: Odds) -> dict:
        """赔率 → 隐含概率（去除抽水）"""
        if not odds:
            return {"home": 0.4, "draw": 0.3, "away": 0.3}
        if not odds.home_win or not odds.draw or not odds.away_win:
            return {"home": 0.4, "draw": 0.3, "away": 0.3}

        # 隐含概率
        raw_home = 1.0 / odds.home_win
        raw_draw = 1.0 / odds.draw
        raw_away = 1.0 / odds.away_win

        # 去除抽水（标准化）
        total = raw_home + raw_draw + raw_away
        return {
            "home": raw_home / total,
            "draw": raw_draw / total,
            "away": raw_away / total,
        }

    def _calc_form_prob(self, match_id: int, db: Session, home_name: str, away_name: str) -> dict:
        """近况状态 → 概率修正"""
        home_form = db.query(RecentForm).filter(
            RecentForm.match_id == match_id, RecentForm.team_side == "home"
        ).limit(5).all()
        away_form = db.query(RecentForm).filter(
            RecentForm.match_id == match_id, RecentForm.team_side == "away"
        ).limit(5).all()

        home_score = self._form_score(home_form)
        away_score = self._form_score(away_form)

        if home_score + away_score == 0:
            return {"home": 0.4, "draw": 0.3, "away": 0.3}

        # 基于近况得分计算概率
        total = home_score + away_score
        home_strength = home_score / total
        away_strength = away_score / total

        draw_prob = 0.25 + 0.05 * (1 - abs(home_strength - away_strength) * 2)
        remaining = 1 - draw_prob
        return {
            "home": home_strength * remaining,
            "draw": draw_prob,
            "away": away_strength * remaining,
        }

    def _form_score(self, records: list) -> float:
        """计算近况得分（近期权重更高）"""
        score = 0.0
        weights = [1.0, 0.9, 0.8, 0.7, 0.6]  # 越近权重越大
        for i, r in enumerate(records[:5]):
            w = weights[i] if i < len(weights) else 0.5
            if r.result == "win":
                score += 3 * w
            elif r.result == "draw":
                score += 1 * w
        return score

    def _calc_h2h_prob(self, match_id: int, db: Session) -> dict:
        """历史交锋 → 概率"""
        records = db.query(HeadToHead).filter(HeadToHead.match_id == match_id).limit(10).all()
        if not records:
            return {"home": 0.4, "draw": 0.3, "away": 0.3}

        home_wins = sum(1 for r in records if r.result == "home")
        draws = sum(1 for r in records if r.result == "draw")
        away_wins = sum(1 for r in records if r.result == "away")
        total = len(records)

        return {
            "home": home_wins / total,
            "draw": draws / total,
            "away": away_wins / total,
        }

    def _calc_injury_adjustment(self, match_id: int, db: Session) -> dict:
        """伤停影响 → 概率调整值（负数表示削弱）"""
        home_injuries = db.query(InjurySuspension).filter(
            InjurySuspension.match_id == match_id, InjurySuspension.team_side == "home"
        ).all()
        away_injuries = db.query(InjurySuspension).filter(
            InjurySuspension.match_id == match_id, InjurySuspension.team_side == "away"
        ).all()

        # 每个伤病球员扣减（首发球员影响更大）
        home_penalty = sum(0.02 if r.starts else 0.01 for r in home_injuries)
        away_penalty = sum(0.02 if r.starts else 0.01 for r in away_injuries)

        return {
            "home_penalty": -min(home_penalty, 0.10),  # 最多扣10%
            "away_penalty": -min(away_penalty, 0.10),
            "home_count": len(home_injuries),
            "away_count": len(away_injuries),
        }

    def _calc_league_prob(self) -> dict:
        """联赛特性概率（v2.0新增）- 基于联赛历史统计"""
        return {
            "home": self.params.home_win_baseline,
            "draw": self.params.draw_baseline,
            "away": self.params.away_win_baseline,
        }

    def _merge_factors(self, elo: dict, odds: dict, form: dict, h2h: dict, injury: dict, league: dict = None) -> dict:
        """加权融合所有因子（v2.0使用联赛特化权重）"""
        w = self.weights
        
        # 如果没有联赛概率，使用默认值
        if league is None:
            league = {"home": 0.42, "draw": 0.28, "away": 0.30}

        home = (elo["home"] * w.get("elo", 0.25) + 
                odds["home"] * w.get("odds", 0.20) +
                form["home"] * w.get("form", 0.30) + 
                h2h["home"] * w.get("h2h", 0.10) +
                league["home"] * w.get("league", 0.05))
        draw = (elo["draw"] * w.get("elo", 0.25) + 
                odds["draw"] * w.get("odds", 0.20) +
                form["draw"] * w.get("form", 0.30) + 
                h2h["draw"] * w.get("h2h", 0.10) +
                league["draw"] * w.get("league", 0.05))
        away = (elo["away"] * w.get("elo", 0.25) + 
                odds["away"] * w.get("odds", 0.20) +
                form["away"] * w.get("form", 0.30) + 
                h2h["away"] * w.get("h2h", 0.10) +
                league["away"] * w.get("league", 0.05))

        # 伤停调整
        home += injury.get("home_penalty", 0)
        away += injury.get("away_penalty", 0)

        # 确保概率合法
        home = max(home, 0.05)
        draw = max(draw, 0.05)
        away = max(away, 0.05)
        total = home + draw + away
        return {"home": home / total, "draw": draw / total, "away": away / total}

    def _save_prediction_analysis(
        self,
        db: Session,
        match_id: int,
        home_team: Team,
        away_team: Team,
        elo_prob: dict,
        odds,
        form_prob: dict,
        h2h_prob: dict,
        injury_adj: dict,
        final_prob: dict,
        confidence: float,
        prob_diff: float,
        recommendation: str,
        confidence_pass: bool,
        value_bet: dict,
        home_goals: float,
        away_goals: float,
        over_2_5: float,
        match,
        three_source_prob: dict = None,
        adjustment_details: dict = None,
    ):
        """
        保存完整的预测分析记录到数据库（v3.0三源融合）
        """
        try:
            # 检查是否已有记录（更新或新建）
            existing = db.query(PredictionAnalysis).filter(
                PredictionAnalysis.match_id == match_id
            ).first()

            # 获取交锋记录
            h2h_records = db.query(HeadToHead).filter(
                HeadToHead.match_id == match_id
            ).limit(10).all()
            h2h_list = [
                {
                    "date": r.match_date,
                    "home": r.home_team,
                    "away": r.away_team,
                    "score": r.full_score,
                    "result": r.result,
                }
                for r in h2h_records
            ]

            # 获取近况记录
            home_form = db.query(RecentForm).filter(
                RecentForm.match_id == match_id,
                RecentForm.team_side == "home"
            ).limit(5).all()
            away_form = db.query(RecentForm).filter(
                RecentForm.match_id == match_id,
                RecentForm.team_side == "away"
            ).limit(5).all()
            form_home_list = [
                {"date": r.match_date, "score": r.full_score, "result": r.result}
                for r in home_form
            ]
            form_away_list = [
                {"date": r.match_date, "score": r.full_score, "result": r.result}
                for r in away_form
            ]

            # 获取伤停球员
            home_injuries = db.query(InjurySuspension).filter(
                InjurySuspension.match_id == match_id,
                InjurySuspension.team_side == "home"
            ).all()
            away_injuries = db.query(InjurySuspension).filter(
                InjurySuspension.match_id == match_id,
                InjurySuspension.team_side == "away"
            ).all()
            injury_home_list = [
                {"name": r.player_name, "position": r.position, "injured": bool(r.is_injured), "suspended": bool(r.is_suspended)}
                for r in home_injuries
            ]
            injury_away_list = [
                {"name": r.player_name, "position": r.position, "injured": bool(r.is_injured), "suspended": bool(r.is_suspended)}
                for r in away_injuries
            ]

            # 推荐级别
            rec_level = "watch"
            if "强烈推荐" in recommendation:
                rec_level = "strong"
            elif "推荐" in recommendation:
                rec_level = "recommend"
            elif "谨慎" in recommendation:
                rec_level = "cautious"

            # 计算因子一致性（简化版）
            directions = []
            for p in [final_prob, self._calc_odds_prob(odds) if odds else elo_prob, form_prob]:
                if p["home"] > p["draw"] and p["home"] > p["away"]:
                    directions.append("home")
                elif p["away"] > p["draw"] and p["away"] > p["home"]:
                    directions.append("away")
                else:
                    directions.append("draw")
            agreement = directions.count(max(directions, key=directions.count)) / len(directions) if directions else 0

            # 赔率偏差
            odds_deviation = 0
            if odds and value_bet and value_bet.get("is_value"):
                odds_deviation = value_bet.get("deviation", 0)

            if existing:
                # 更新现有记录
                existing.final_prob_home = final_prob["home"]
                existing.final_prob_draw = final_prob["draw"]
                existing.final_prob_away = final_prob["away"]
                existing.confidence = confidence
                existing.prob_diff = prob_diff
                existing.factor_agreement = agreement
                existing.confidence_pass = 1 if confidence_pass else 0
                existing.recommendation = recommendation
                existing.recommendation_level = rec_level
                existing.predicted_score = f"{round(home_goals)}:{round(away_goals)}"
                existing.predicted_home_goals = home_goals
                existing.predicted_away_goals = away_goals
                existing.over_2_5_prob = over_2_5
                existing.analysis_updated_at = datetime.now()

                # 价值发现
                if value_bet and value_bet.get("is_value"):
                    existing.is_discovery = 1
                    existing.discovery_direction = value_bet.get("direction", "")
                    existing.discovery_deviation = value_bet.get("deviation", 0)
                    existing.discovery_odds = value_bet.get("odds", 0)
                    existing.discovery_prob = value_bet.get("prob", 0)
            else:
                # 新建记录
                analysis = PredictionAnalysis(
                    match_id=match_id,
                    model_version=MODEL_VERSION,
                    league_code=self.params.league_code,
                    home_team=home_team.name if home_team else "",
                    away_team=away_team.name if away_team else "",

                    # ELO
                    elo_home=home_team.elo_rating or 1500,
                    elo_away=away_team.elo_rating or 1500,
                    elo_prob_home=elo_prob["home"],
                    elo_prob_draw=elo_prob["draw"],
                    elo_prob_away=elo_prob["away"],
                    elo_prob_source="footywow" if home_team.elo_rating else "default",

                    # 赔率
                    odds_home=odds.home_win if odds else None,
                    odds_draw=odds.draw if odds else None,
                    odds_away=odds.away_win if odds else None,
                    odds_prob_home=self._calc_odds_prob(odds)["home"] if odds else elo_prob["home"],
                    odds_prob_draw=self._calc_odds_prob(odds)["draw"] if odds else elo_prob["draw"],
                    odds_prob_away=self._calc_odds_prob(odds)["away"] if odds else elo_prob["away"],
                    odds_prob_deviation=odds_deviation,

                    # 近况
                    form_home_score=form_prob.get("home", 0) * 10,
                    form_away_score=form_prob.get("away", 0) * 10,
                    form_home_records=json.dumps(form_home_list),
                    form_away_records=json.dumps(form_away_list),
                    form_prob_home=form_prob["home"],
                    form_prob_draw=form_prob["draw"],
                    form_prob_away=form_prob["away"],

                    # 交锋
                    h2h_records=json.dumps(h2h_list),
                    h2h_home_wins=sum(1 for r in h2h_list if r.get("result") == "home"),
                    h2h_draws=sum(1 for r in h2h_list if r.get("result") == "draw"),
                    h2h_away_wins=sum(1 for r in h2h_list if r.get("result") == "away"),
                    h2h_prob_home=h2h_prob["home"],
                    h2h_prob_draw=h2h_prob["draw"],
                    h2h_prob_away=h2h_prob["away"],

                    # 伤停
                    injury_home=json.dumps(injury_home_list),
                    injury_away=json.dumps(injury_away_list),
                    injury_home_penalty=injury_adj.get("home_penalty", 0),
                    injury_away_penalty=injury_adj.get("away_penalty", 0),

                    # 联赛特性
                    league_home_baseline=self.params.home_win_baseline,
                    league_draw_baseline=self.params.draw_baseline,
                    league_away_baseline=self.params.away_win_baseline,
                    league_home_advantage=self.params.home_advantage,

                    # 因子权重
                    weight_elo=self.weights.get("elo", 0.25),
                    weight_odds=self.weights.get("odds", 0.20),
                    weight_form=self.weights.get("form", 0.30),
                    weight_h2h=self.weights.get("h2h", 0.10),
                    weight_injury=self.weights.get("injury", 0.10),
                    weight_league=self.weights.get("league", 0.05),

                    # 最终结果
                    final_prob_home=final_prob["home"],
                    final_prob_draw=final_prob["draw"],
                    final_prob_away=final_prob["away"],

                    # 置信度
                    confidence=confidence,
                    prob_diff=prob_diff,
                    factor_agreement=agreement,
                    confidence_pass=1 if confidence_pass else 0,

                    # 推荐
                    recommendation=recommendation,
                    recommendation_level=rec_level,

                    # 价值发现
                    is_discovery=1 if value_bet and value_bet.get("is_value") else 0,
                    discovery_direction=value_bet.get("direction") if value_bet and value_bet.get("is_value") else None,
                    discovery_deviation=value_bet.get("deviation") if value_bet and value_bet.get("is_value") else None,
                    discovery_odds=value_bet.get("odds") if value_bet and value_bet.get("is_value") else None,
                    discovery_prob=value_bet.get("prob") if value_bet and value_bet.get("is_value") else None,

                    # 比分
                    predicted_score=f"{round(home_goals)}:{round(away_goals)}",
                    predicted_home_goals=home_goals,
                    predicted_away_goals=away_goals,
                    over_2_5_prob=over_2_5,

                    # 赛果（如果有）
                    actual_score_home=match.home_score if match and match.home_score is not None else None,
                    actual_score_away=match.away_score if match and match.away_score is not None else None,
                    actual_result=self._get_actual_result(match),
                    analysis_updated_at=datetime.now(),
                )
                db.add(analysis)

            db.commit()
            logger.info(f"预测分析记录已保存: match_id={match_id}")

        except Exception as e:
            logger.error(f"保存预测分析记录失败: {e}")
            db.rollback()

    def _get_actual_result(self, match) -> str:
        """从比赛获取实际结果"""
        if not match or match.home_score is None or match.away_score is None:
            return None
        if match.home_score > match.away_score:
            return "home"
        elif match.home_score < match.away_score:
            return "away"
        else:
            return "draw"

    def _predict_goals(self, match_id: int, db: Session, home: Team, away: Team, prob: dict) -> tuple:
        """泊松分布预测进球数"""
        # 从特征数据获取场均进失球
        feature = db.query(MatchFeature).filter(MatchFeature.match_id == match_id).first()

        home_attack = 1.3  # 默认
        away_attack = 1.1
        home_defense = 1.0
        away_defense = 1.0

        if feature and feature.goal_avg:
            ga = feature.goal_avg
            if isinstance(ga, dict):
                try:
                    home_attack = float(ga.get("homeGoalAvgCnt", 1.3))
                    away_attack = float(ga.get("awayGoalAvgCnt", 1.1))
                except (ValueError, TypeError):
                    pass

        if feature and feature.loss_goal_avg:
            lga = feature.loss_goal_avg
            if isinstance(lga, dict):
                try:
                    home_defense = float(lga.get("homeLossGoalAvgCnt", 1.0))
                    away_defense = float(lga.get("awayLossGoalAvgCnt", 1.0))
                except (ValueError, TypeError):
                    pass

        # 限制场均数据合理范围 (0.5 ~ 3.0)
        home_attack = max(0.5, min(home_attack, 3.0))
        away_attack = max(0.5, min(away_attack, 3.0))
        home_defense = max(0.5, min(home_defense, 2.5))
        away_defense = max(0.5, min(away_defense, 2.5))

        # 期望进球 = (攻击力 + 对手失球) / 2 × 主场修正
        home_expected = (home_attack + away_defense) / 2 * 1.1  # 主场加成10%
        away_expected = (away_attack + home_defense) / 2

        # 限制合理范围 (0.3 ~ 3.5)
        home_expected = max(0.3, min(home_expected, 3.5))
        away_expected = max(0.3, min(away_expected, 3.0))

        return home_expected, away_expected

    def _calc_over_2_5(self, home_goals: float, away_goals: float) -> float:
        """计算大2.5球概率（泊松分布）"""
        total_expected = home_goals + away_goals
        # P(X > 2.5) = 1 - P(X <= 2) 其中 X ~ Poisson(total)
        p0 = math.exp(-total_expected)
        p1 = total_expected * p0
        p2 = (total_expected ** 2 / 2) * p0
        return 1 - (p0 + p1 + p2)

    def _calc_confidence_v2(self, final: dict, odds: dict, form: dict) -> tuple:
        """计算预测置信度（v2.0增强版）
        返回: (confidence, prob_diff)
        """
        probs = [final["home"], final["draw"], final["away"]]
        max_prob = max(probs)
        sorted_probs = sorted(probs, reverse=True)
        prob_diff = sorted_probs[0] - sorted_probs[1]  # 第一名与第二名的差距

        # 各因子是否指向同一方向
        directions = []
        for p in [final, odds, form]:
            if p["home"] > p["draw"] and p["home"] > p["away"]:
                directions.append("home")
            elif p["away"] > p["draw"] and p["away"] > p["home"]:
                directions.append("away")
            else:
                directions.append("draw")

        agreement = directions.count(max(directions, key=directions.count)) / len(directions)

        # 置信度 = 最大概率 × 因子一致性 × 概率差加成
        prob_diff_bonus = min(prob_diff * 0.5, 0.15)  # 概率差加成，最多+15%
        confidence = max_prob * (0.5 + 0.4 * agreement) + prob_diff_bonus
        return min(confidence, 0.95), prob_diff

    def _check_confidence_gate(self, confidence: float, prob_diff: float) -> bool:
        """置信度门禁检查（v2.0新增）
        必须同时满足：
        1. 置信度 >= 联赛门槛
        2. 概率差 >= 联赛最小概率差
        """
        return (confidence >= self.params.confidence_threshold and 
                prob_diff >= self.params.min_prob_diff)

    def _check_confidence_gate_v2(self, confidence: float, ev: float) -> bool:
        """置信度门禁检查（EV版本 v3.0优化版）
        从数据库读取配置，必须同时满足：
        1. 置信度 >= min_confidence_threshold（默认40%）
        2. EV > min_ev_threshold（默认0%）
        3. EV < max_ev_threshold（默认25%，避免过度追逐高赔率）
        
        EV = 概率 × 赔率 - 1
        """
        # 从数据库加载配置
        config = get_ev_config()
        min_ev = config.get('min_ev_threshold', 0.0)
        max_ev = config.get('max_ev_threshold', 0.25)
        min_conf = config.get('min_confidence_threshold', 0.40)
        return (confidence >= min_conf and ev > min_ev and ev < max_ev)

    def _get_recommendation_v2(self, prob: dict, confidence: float, prob_diff: float, confidence_pass: bool) -> str:
        """生成推荐（v2.0带置信度门禁）"""
        # 找出概率最高的方向
        if prob["home"] > prob["draw"] and prob["home"] > prob["away"]:
            direction = "主胜"
            max_prob = prob["home"]
        elif prob["away"] > prob["draw"] and prob["away"] > prob["home"]:
            direction = "客胜"
            max_prob = prob["away"]
        else:
            direction = "平局"
            max_prob = prob["draw"]

        # 未通过置信度门禁
        if not confidence_pass:
            return f"观望（置信度不足: {confidence:.0%}, 概率差{prob_diff:.0%}）"

        # 通过门禁，根据概率给出推荐级别
        if max_prob >= self.params.strong_recommend_threshold:
            return f"强烈推荐{direction}"
        elif max_prob >= self.params.confidence_threshold:
            return f"推荐{direction}"
        else:
            return f"谨慎推荐{direction}"

    def _get_recommendation_from_arbitration(
        self, 
        prob: dict, 
        arbitration: dict, 
        confidence: float, 
        prob_diff: float, 
        confidence_pass: bool
    ) -> str:
        """
        基于决策仲裁结果生成推荐（简化版：5星/4星/3星/观望）
        
        Args:
            prob: 最终概率
            arbitration: 决策仲裁结果
            confidence: 置信度
            prob_diff: 概率差
            confidence_pass: 是否通过置信度门禁
        
        Returns:
            推荐字符串：⭐⭐⭐⭐⭐推荐X胜 / ⭐⭐⭐⭐推荐X胜 / ⭐⭐⭐推荐X胜 / 观望
        """
        final_direction = arbitration.get("final_direction", "home")
        
        # 方向映射
        direction_map = {
            "home": "主胜",
            "draw": "平局", 
            "away": "客胜"
        }
        direction = direction_map.get(final_direction, "主胜")
        
        # 未通过置信度门禁 -> 观望
        if not confidence_pass:
            return f"观望（置信度不足: {confidence:.0%}, 概率差{prob_diff:.0%}）"
        
        # 基于多模型一致数量确定星级
        multi_model = arbitration.get("multi_model", {})
        signal_level = multi_model.get("signal_level", "")
        agreement_count = multi_model.get("agreement_count", 0)
        
        # 只有4/4或3/4模型一致才推荐，否则观望
        if agreement_count >= 4:
            # 4/4模型一致 -> 5星
            return f"⭐⭐⭐⭐⭐推荐{direction}"
        elif agreement_count >= 3:
            # 3/4模型一致 -> 4星
            return f"⭐⭐⭐⭐推荐{direction}"
        elif agreement_count >= 2:
            # 2/4模型一致 -> 3星
            return f"⭐⭐⭐推荐{direction}"
        else:
            # 低于2个模型一致 -> 观望
            return f"观望（模型一致数不足: {agreement_count}/4）"

    def _calc_confidence(self, final: dict, odds: dict, form: dict) -> float:
        """计算预测置信度（保留兼容）"""
        confidence, _ = self._calc_confidence_v2(final, odds, form)
        return confidence

    def _get_recommendation(self, prob: dict) -> str:
        """生成推荐（保留兼容）"""
        return self._get_recommendation_v2(prob, 0.5, 0.1, True)

    def _detect_value_bet(self, prob: dict, odds: Odds | None, market_prob: dict = None) -> dict | None:
        """
        v3.0价值判断层（偏差+EV+VR组合）
        
        判断逻辑：
        1. 偏差筛选：model_prob - market_prob > discovery_threshold
        2. VR排除：VR = market_prob / model_prob ≥ vr_gate 时标记为“市场高估”
        3. EV确认：EV = model_prob × odds - 1 > ev_min_threshold
        4. 赔率范围：限制在 value_odds_min ~ value_odds_max
        
        Returns:
            价值判断结果字典，包含各方向的VR/EV/偏差分析
        """
        if not odds or not odds.home_win:
            return None
        
        params = self.params
        config = params.get_value_judgment_config()
        
        # 如果没有市场概率，用赔率隐含概率
        if not market_prob:
            raw_home = 1.0 / odds.home_win if odds.home_win else 0.33
            raw_draw = 1.0 / odds.draw if odds.draw else 0.33
            raw_away = 1.0 / odds.away_win if odds.away_win else 0.33
            total = raw_home + raw_draw + raw_away
            market_prob = {"home": raw_home/total, "draw": raw_draw/total, "away": raw_away/total}
        
        directions = {
            "home": {"odds": odds.home_win, "cn": "主胜"},
            "draw": {"odds": odds.draw, "cn": "平局"},
            "away": {"odds": odds.away_win, "cn": "客胜"},
        }
        
        results = {}
        best_value = None
        best_ev = -999
        
        for direction, info in directions.items():
            odds_val = info["odds"]
            if not odds_val:
                continue
            
            model_prob = prob[direction]
            mkt_prob = market_prob[direction]
            implied_prob = 1 / odds_val
            
            # 1. 偏差计算
            deviation = model_prob - implied_prob
            
            # 2. VR计算（市场概率/模型概率）
            vr = mkt_prob / model_prob if model_prob > 0 else 999
            is_overvalued = params.enable_vr_filter and vr >= params.vr_gate
            
            # 3. EV计算
            ev = model_prob * odds_val - 1
            is_positive_ev = params.enable_ev_filter and ev > params.ev_min_threshold
            
            # 4. 赔率范围检查
            in_odds_range = params.value_odds_min <= odds_val <= params.value_odds_max
            
            # 综合判断
            is_value = (
                deviation > params.discovery_threshold and  # 偏差门槛
                not is_overvalued and                        # 未被VR排除
                is_positive_ev and                           # EV正期望
                in_odds_range                                # 赔率范围内
            )
            
            # 价值等级
            if is_value:
                if ev >= params.ev_strong_threshold:
                    value_level = "strong"  # 强价值
                else:
                    value_level = "normal"  # 普通价值
            else:
                value_level = "none"
            
            results[direction] = {
                "model_prob": round(model_prob, 4),
                "market_prob": round(mkt_prob, 4),
                "implied_prob": round(implied_prob, 4),
                "odds": odds_val,
                "deviation": round(deviation, 4),
                "vr": round(vr, 4),
                "ev": round(ev, 4),
                "is_overvalued": is_overvalued,
                "is_positive_ev": is_positive_ev,
                "in_odds_range": in_odds_range,
                "is_value": is_value,
                "value_level": value_level,
                "direction_cn": info["cn"],
            }
            
            # 记录最佳价值方向
            if is_value and ev > best_ev:
                best_ev = ev
                best_value = direction
        
        # 返回结果
        output = {
            "has_value": best_value is not None,
            "best_direction": best_value,
            "directions": results,
        }
        
        if best_value:
            d = results[best_value]
            output["summary"] = (
                f"{d['direction_cn']} 偏差+{d['deviation']:.1%} "
                f"EV+{d['ev']:.1%} VR={d['vr']:.2f}"
            )
        
        return output
    
    def _detect_cold_surprise(self, prob: dict, odds: Odds | None) -> str | None:
        """
        检测冷门发现（使用联赛配置规则）
        规则：低赔方(热门)实际胜率低于预期，发生冷门概率较高
        """
        if not odds or not odds.home_win:
            return None
        
        # 获取各方向的赔率
        home_odds = odds.home_win
        away_odds = odds.away_win
        
        surprises = []
        
        # 遍历联赛配置的冷门发现规则
        for rule in self.params.cold_surprise_rules:
            if not rule.enabled:
                continue
            
            # 判断冷门类型
            if rule.upset_type == "away_win":
                # 客队赢冷门：主队是热门（低赔）
                if home_odds and home_odds <= rule.favorite_odds_max:
                    # 主队获胜概率被高估的可能性
                    if prob["away"] > prob["home"] * 0.5:  # 客队有一定概率
                        surprises.append(f"客胜冷门(主赔{home_odds:.2f},客概率{prob['away']:.0%})")
            elif rule.upset_type == "draw_win":
                # 平局冷门：平局被低估
                if prob["draw"] > 0.25:  # 模型认为平局有一定概率
                    surprises.append(f"平局冷门(平概率{prob['draw']:.0%})")
        
        return surprises[0] if surprises else None
    
    def _detect_trap_alert(self, odds: Odds | None) -> str | None:
        """
        检测赔率陷阱（使用联赛配置规则）
        规则：某些赔率区间实际胜率低于隐含概率，是陷阱
        """
        if not odds or not odds.home_win:
            return None
        
        traps = []
        
        # 遍历联赛配置的陷阱检测规则
        for rule in self.params.trap_rules:
            if not rule.enabled:
                continue
            
            # 获取对应方向的赔率
            if rule.direction == "home":
                odds_val = odds.home_win
            elif rule.direction == "draw":
                odds_val = odds.draw
            elif rule.direction == "away":
                odds_val = odds.away_win
            else:
                continue
            
            if not odds_val or odds_val < rule.min_odds or odds_val > rule.max_odds:
                continue
            
            # 陷阱条件：赔率隐含概率 > 实际平均胜率上限
            implied_prob = 1 / odds_val
            if implied_prob > rule.max_actual_rate:
                direction_cn = {"home": "主胜", "draw": "平局", "away": "客胜"}[rule.direction]
                traps.append(f"{direction_cn}陷阱(赔率{odds_val:.2f},隐含{implied_prob:.0%})⚠️")
        
        return traps[0] if traps else None
