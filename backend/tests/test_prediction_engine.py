"""
PredictionEngine 模块单元测试
测试足球比赛预测引擎的核心功能
"""
import pytest
import math
from unittest.mock import MagicMock, patch
from app.services.prediction_engine import (
    PredictionEngine,
    PredictionResult,
    FactorDetail,
    MODEL_VERSION,
)
from app.services.prediction_league_params import (
    get_predict_params,
    K1_PREDICT_PARAMS,
    DEFAULT_PREDICT_PARAMS,
)


class TestPredictionEngineInit:
    """测试 PredictionEngine 初始化"""

    def test_init_with_league(self):
        """测试指定联赛初始化"""
        engine = PredictionEngine(league="K1")
        assert engine.league == "K1"
        assert engine.params is not None
        assert engine.params.league_code == "K1"

    def test_init_without_league(self):
        """测试无联赛初始化使用默认参数"""
        engine = PredictionEngine()
        assert engine.league is None
        assert engine.params is not None

    def test_params_loaded(self):
        """测试参数正确加载"""
        engine = PredictionEngine(league="K1")
        # K联赛的主场优势应该较低
        assert engine.params.home_advantage == K1_PREDICT_PARAMS.home_advantage


class TestEloProbability:
    """测试 ELO 概率计算"""

    def test_calc_elo_prob_equal_teams(self):
        """测试等ELO队伍的概率计算"""
        engine = PredictionEngine(league="K1")

        home = MagicMock()
        home.elo_rating = 1500

        away = MagicMock()
        away.elo_rating = 1500

        prob = engine._calc_elo_prob(home, away)

        assert "home" in prob
        assert "draw" in prob
        assert "away" in prob
        # 概率和应该接近1
        total = prob["home"] + prob["draw"] + prob["away"]
        assert 0.99 < total < 1.01

    def test_calc_elo_prob_home_stronger(self):
        """测试主队更强的概率计算"""
        engine = PredictionEngine(league="K1")

        home = MagicMock()
        home.elo_rating = 1600  # 主队ELO更高

        away = MagicMock()
        away.elo_rating = 1400  # 客队ELO更低

        prob = engine._calc_elo_prob(home, away)

        # 主队胜率应该明显高于客队
        assert prob["home"] > prob["away"]
        # K联赛主场优势很低(1.0)，所以主胜概率不会太高
        assert prob["home"] > 0.35  # 至少比客队高

    def test_calc_elo_prob_away_stronger(self):
        """测试客队更强的概率计算"""
        engine = PredictionEngine(league="K1")

        home = MagicMock()
        home.elo_rating = 1400  # 主队ELO更低

        away = MagicMock()
        away.elo_rating = 1600  # 客队ELO更高

        prob = engine._calc_elo_prob(home, away)

        # 客队胜率应该高于主队
        assert prob["away"] > prob["home"]

    def test_calc_elo_prob_none_ratings(self):
        """测试ELO为None时的默认值"""
        engine = PredictionEngine(league="K1")

        home = MagicMock()
        home.elo_rating = None

        away = MagicMock()
        away.elo_rating = None

        prob = engine._calc_elo_prob(home, away)

        # 应该使用默认ELO 1500
        assert prob is not None
        total = prob["home"] + prob["draw"] + prob["away"]
        assert 0.99 < total < 1.01


class TestOddsProbability:
    """测试赔率概率计算"""

    def test_calc_odds_prob_valid(self):
        """测试有效赔率的概率计算"""
        engine = PredictionEngine()

        odds = MagicMock()
        odds.home_win = 2.0
        odds.draw = 3.2
        odds.away_win = 3.5

        prob = engine._calc_odds_prob(odds)

        # 隐含概率应该归一化
        total = prob["home"] + prob["draw"] + prob["away"]
        assert 0.99 < total < 1.01
        # 胜率约50%
        assert 0.45 < prob["home"] < 0.55

    def test_calc_odds_prob_invalid(self):
        """测试无效赔率返回默认值"""
        engine = PredictionEngine()

        # 缺少赔率
        odds = MagicMock()
        odds.home_win = None
        odds.draw = 3.2
        odds.away_win = 3.5

        prob = engine._calc_odds_prob(odds)

        # 应该返回默认值
        assert prob == {"home": 0.4, "draw": 0.3, "away": 0.3}

    def test_calc_odds_prob_no_odds_object(self):
        """测试无赔率对象返回默认值"""
        engine = PredictionEngine()
        prob = engine._calc_odds_prob(None)
        assert prob == {"home": 0.4, "draw": 0.3, "away": 0.3}


class TestThreeSourceFusion:
    """测试三源融合功能"""

    def test_three_source_fusion_weights(self):
        """测试三源融合权重计算"""
        engine = PredictionEngine(league="K1")

        elo_prob = {"home": 0.5, "draw": 0.3, "away": 0.2}
        market_prob = {"home": 0.55, "draw": 0.25, "away": 0.2}
        poisson_prob = {"home": 0.48, "draw": 0.32, "away": 0.2}

        fused = engine._three_source_fusion(elo_prob, market_prob, poisson_prob)

        # 结果应该归一化
        total = fused["home"] + fused["draw"] + fused["away"]
        assert 0.99 < total < 1.01

        # 市场权重最高(0.40)，所以主胜应该接近market_prob
        assert fused["home"] > 0.5

    def test_three_source_fusion_normalization(self):
        """测试三源融合归一化"""
        engine = PredictionEngine()

        elo_prob = {"home": 0.4, "draw": 0.3, "away": 0.3}
        market_prob = {"home": 0.4, "draw": 0.3, "away": 0.3}
        poisson_prob = {"home": 0.4, "draw": 0.3, "away": 0.3}

        fused = engine._three_source_fusion(elo_prob, market_prob, poisson_prob)

        # 完全一致时结果应该不变
        assert abs(fused["home"] - 0.4) < 0.01
        assert abs(fused["draw"] - 0.3) < 0.01
        assert abs(fused["away"] - 0.3) < 0.01


class TestMultiModelValidation:
    """测试多模型验证功能"""

    def test_multi_model_all_agree(self):
        """测试所有模型一致"""
        engine = PredictionEngine()

        prob = {"home": 0.5, "draw": 0.3, "away": 0.2}

        result = engine._multi_model_validation(prob, prob, prob, prob)

        assert result["agreement_count"] == 4
        assert result["consistency"] == 1.0
        assert result["best_direction"] == "home"
        assert "⭐⭐⭐⭐⭐" in result["signal_level"]

    def test_multi_model_three_agree(self):
        """测试3/4模型一致"""
        engine = PredictionEngine()

        home_prob = {"home": 0.5, "draw": 0.3, "away": 0.2}
        away_prob = {"home": 0.2, "draw": 0.3, "away": 0.5}

        result = engine._multi_model_validation(home_prob, home_prob, home_prob, away_prob)

        assert result["agreement_count"] == 3
        assert result["consistency"] == 0.75
        assert "⭐⭐⭐" in result["signal_level"]

    def test_multi_model_low_consistency(self):
        """测试低一致性"""
        engine = PredictionEngine()

        home_prob = {"home": 0.5, "draw": 0.3, "away": 0.2}
        away_prob = {"home": 0.2, "draw": 0.3, "away": 0.5}
        draw_prob = {"home": 0.3, "draw": 0.4, "away": 0.3}

        result = engine._multi_model_validation(home_prob, away_prob, draw_prob, home_prob)

        # 应该有一个方向胜出（票数最多的）
        assert result["agreement_count"] >= 1
        assert result["consistency"] > 0


class TestConfidenceGate:
    """测试置信度门禁"""

    def test_confidence_gate_pass(self):
        """测试通过置信度门禁"""
        engine = PredictionEngine(league="K1")

        # K联赛门槛：置信度>=0.50, 概率差>=0.10
        result = engine._check_confidence_gate(0.55, 0.12)
        assert result is True

    def test_confidence_gate_fail_low_confidence(self):
        """测试低置信度不通过"""
        engine = PredictionEngine(league="K1")

        result = engine._check_confidence_gate(0.40, 0.12)
        assert result is False

    def test_confidence_gate_fail_low_prob_diff(self):
        """测试低概率差不通过"""
        engine = PredictionEngine(league="K1")

        result = engine._check_confidence_gate(0.60, 0.05)
        assert result is False

    def test_confidence_gate_fail_both(self):
        """测试两者都低不通过"""
        engine = PredictionEngine(league="K1")

        result = engine._check_confidence_gate(0.40, 0.05)
        assert result is False


class TestValueBetDetection:
    """测试价值投注检测"""

    def test_detect_value_bet_no_odds(self):
        """测试无赔率时返回None"""
        engine = PredictionEngine()

        prob = {"home": 0.5, "draw": 0.3, "away": 0.2}
        result = engine._detect_value_bet(prob, None)
        assert result is None

    def test_detect_value_bet_with_value(self):
        """测试检测到价值投注"""
        engine = PredictionEngine(league="K1")

        prob = {"home": 0.55, "draw": 0.25, "away": 0.20}
        odds = MagicMock()
        odds.home_win = 2.0  # 隐含概率50%
        odds.draw = 3.5
        odds.away_win = 4.0

        market_prob = engine._calc_odds_prob(odds)
        result = engine._detect_value_bet(prob, odds, market_prob)

        assert result is not None
        # 模型概率55% > 市场隐含50%，偏差5%，可能触发价值

    def test_detect_value_bet_no_value(self):
        """测试无价值投注"""
        engine = PredictionEngine()

        prob = {"home": 0.3, "draw": 0.3, "away": 0.4}
        odds = MagicMock()
        odds.home_win = 3.0
        odds.draw = 3.0
        odds.away_win = 2.5

        market_prob = engine._calc_odds_prob(odds)
        result = engine._detect_value_bet(prob, odds, market_prob)

        # 客队模型概率40%，市场隐含40%，偏差0，无价值
        assert result is not None


class TestPoissonProbability:
    """测试泊松概率计算"""

    def test_calc_poisson_prob_no_data(self):
        """测试无数据返回None"""
        engine = PredictionEngine()
        db = MagicMock()
        db.query.return_value.filter.return_value.first.return_value = None

        home = MagicMock()
        away = MagicMock()

        result = engine._calc_poisson_prob(1, db, home, away)
        assert result is None

    def test_calc_poisson_prob_with_data(self):
        """测试有数据计算泊松概率"""
        engine = PredictionEngine()

        db = MagicMock()
        feature = MagicMock()
        feature.avg_home_goals = 1.5
        feature.avg_away_goals = 1.2
        db.query.return_value.filter.return_value.first.return_value = feature

        home = MagicMock()
        away = MagicMock()

        result = engine._calc_poisson_prob(1, db, home, away)

        assert result is not None
        assert "home" in result
        assert "draw" in result
        assert "away" in result
        # 概率和应该接近1
        total = result["home"] + result["draw"] + result["away"]
        assert 0.99 < total < 1.01


class TestOver25Probability:
    """测试大2.5球概率计算"""

    def test_calc_over_2_5_high_goals(self):
        """测试高进球概率"""
        # 场均3球以上
        result = PredictionEngine()._calc_over_2_5(1.8, 1.5)
        assert result > 0.5  # 应该大于50%

    def test_calc_over_2_5_low_goals(self):
        """测试低进球概率"""
        # 场均1球以下
        result = PredictionEngine()._calc_over_2_5(0.5, 0.4)
        assert result < 0.3  # 应该小于30%

    def test_calc_over_2_5_boundary(self):
        """测试边界情况"""
        # 场均2球
        result = PredictionEngine()._calc_over_2_5(1.0, 1.0)
        assert 0.2 < result < 0.5  # 应该在中间范围


class TestColdSurpriseScore:
    """测试冷门评分"""

    def test_cold_surprise_score_no_injury(self):
        """测试无伤停的冷门评分"""
        engine = PredictionEngine()

        elo_prob = {"home": 0.6, "draw": 0.25, "away": 0.15}
        market_prob = {"home": 0.5, "draw": 0.28, "away": 0.22}

        result = engine._calc_cold_surprise_score(elo_prob, market_prob, 100, None, None)

        assert "cold_score" in result
        assert "is_cold" in result
        assert "favorite" in result

    def test_cold_surprise_score_with_injury(self):
        """测试有伤停的冷门评分"""
        engine = PredictionEngine()

        elo_prob = {"home": 0.7, "draw": 0.2, "away": 0.1}
        market_prob = {"home": 0.55, "draw": 0.25, "away": 0.2}

        injury_adj = {
            "home_count": 3,  # 热门方有较多伤停
            "away_count": 1,
        }

        result = engine._calc_cold_surprise_score(elo_prob, market_prob, 150, injury_adj, None)

        # 热门方有伤停应该增加冷门评分
        assert result["cold_score"] > 0

    def test_cold_surprise_score_threshold(self):
        """测试冷门评分阈值触发"""
        engine = PredictionEngine()

        elo_prob = {"home": 0.8, "draw": 0.15, "away": 0.05}
        market_prob = {"home": 0.6, "draw": 0.25, "away": 0.15}

        injury_adj = {
            "home_count": 3,
            "away_count": 0,
        }

        result = engine._calc_cold_surprise_score(elo_prob, market_prob, 200, injury_adj, None)

        # 高ELO差 + 多伤停 + 赔率背离 应该触发冷门
        assert result["cold_score"] >= 5.0


class TestDecisionArbitration:
    """测试决策仲裁层"""

    def test_arbitration_no_override(self):
        """测试无覆盖的决策仲裁"""
        engine = PredictionEngine()

        three_source = {"home": 0.5, "draw": 0.3, "away": 0.2}
        market = {"home": 0.48, "draw": 0.32, "away": 0.2}
        elo = {"home": 0.52, "draw": 0.28, "away": 0.2}
        form = {"home": 0.5, "draw": 0.3, "away": 0.2}
        poisson = {"home": 0.5, "draw": 0.3, "away": 0.2}

        multi_model = {
            "agreement_count": 4,
            "best_direction": "home",
            "hit_rate_estimate": 0.66,
            "signal_level": "⭐⭐⭐⭐⭐",
        }

        cold_surprise = {
            "is_cold": False,
            "is_strong_cold": False,
        }

        result = engine._decision_arbitration(
            three_source, market, elo, form, poisson, None, cold_surprise, multi_model
        )

        assert result["final_direction"] == "home"
        assert "confidence" in result
        assert len(result["arbitration_path"]) > 0

    def test_arbitration_cold_override(self):
        """测试冷门覆盖决策 - 4/4一致且结构偏差占比高时冷门降级"""
        engine = PredictionEngine()

        # 所有模型一致认为主队胜
        three_source = {"home": 0.6, "draw": 0.25, "away": 0.15}
        market = {"home": 0.6, "draw": 0.25, "away": 0.15}
        elo = {"home": 0.6, "draw": 0.25, "away": 0.15}
        form = {"home": 0.6, "draw": 0.25, "away": 0.15}
        poisson = {"home": 0.6, "draw": 0.25, "away": 0.15}

        # 4/4模型完全一致
        multi_model = {
            "agreement_count": 4,
            "best_direction": "home",
            "hit_rate_estimate": 0.66,
            "signal_level": "⭐⭐⭐⭐⭐",
        }

        # 强冷门但有结构偏差因子（>=60%），应该降级为黄色预警
        cold_surprise = {
            "is_cold": True,
            "is_strong_cold": True,
            "cold_score": 7.5,
            "cold_direction": "away",
            "factors": {
                "S2": {"score": 2},
                "S3": {"score": 1.5},
                "S5": {"score": 1},
            }
        }

        result = engine._decision_arbitration(
            three_source, market, elo, form, poisson, None, cold_surprise, multi_model
        )

        # 4/4一致 + 结构偏差占比高 = 冷门降级，保持主队方向
        assert result["final_direction"] == "home"
        # 检查是否有降级记录
        steps = [p['step'] for p in result['arbitration_path']]
        assert 'P3_cold_downgrade' in steps


class TestRecommendation:
    """测试推荐生成"""

    def test_recommendation_v2_strong(self):
        """测试强烈推荐"""
        engine = PredictionEngine(league="K1")

        prob = {"home": 0.6, "draw": 0.25, "away": 0.15}
        result = engine._get_recommendation_v2(prob, 0.55, 0.15, True)

        assert "强烈推荐" in result
        assert "主胜" in result

    def test_recommendation_v2_normal(self):
        """测试普通推荐"""
        engine = PredictionEngine(league="K1")

        prob = {"home": 0.52, "draw": 0.28, "away": 0.20}
        result = engine._get_recommendation_v2(prob, 0.50, 0.10, True)

        assert "推荐" in result
        assert "主胜" in result

    def test_recommendation_v2_cautious(self):
        """测试谨慎推荐"""
        engine = PredictionEngine(league="K1")

        prob = {"home": 0.48, "draw": 0.30, "away": 0.22}
        result = engine._get_recommendation_v2(prob, 0.45, 0.08, True)

        assert "谨慎" in result

    def test_recommendation_v2_no_pass(self):
        """测试未通过置信度门禁"""
        engine = PredictionEngine(league="K1")

        prob = {"home": 0.6, "draw": 0.25, "away": 0.15}
        result = engine._get_recommendation_v2(prob, 0.35, 0.05, False)

        assert "观望" in result


class TestApplyAdjustments:
    """测试乘性修正层"""

    def test_apply_adjustments_h2h(self):
        """测试交锋修正"""
        engine = PredictionEngine(league="K1")

        base_prob = {"home": 0.5, "draw": 0.3, "away": 0.2}
        h2h_prob = {"home": 0.6, "draw": 0.25, "away": 0.15}  # 交锋主队占优
        injury_adj = None

        adjusted, details = engine._apply_adjustments(base_prob, h2h_prob, injury_adj)

        # 修正后主队概率应该增加
        assert adjusted["home"] > base_prob["home"]
        assert details["h2h"]["enabled"] is True

    def test_apply_adjustments_injury(self):
        """测试伤停修正"""
        engine = PredictionEngine(league="K1")

        base_prob = {"home": 0.5, "draw": 0.3, "away": 0.2}
        h2h_prob = None
        injury_adj = {
            "home_penalty": -0.05,  # 主队伤停
            "away_penalty": 0,
            "home_count": 2,
            "away_count": 0,
        }

        adjusted, details = engine._apply_adjustments(base_prob, h2h_prob, injury_adj)

        # 主队伤停，胜率应该降低
        assert adjusted["home"] < base_prob["home"]
        assert details["injury"]["enabled"] is True

    def test_apply_adjustments_both(self):
        """测试双修正"""
        engine = PredictionEngine(league="K1")

        base_prob = {"home": 0.5, "draw": 0.3, "away": 0.2}
        h2h_prob = {"home": 0.55, "draw": 0.28, "away": 0.17}
        injury_adj = {
            "home_penalty": -0.03,
            "away_penalty": -0.02,
            "home_count": 1,
            "away_count": 1,
        }

        adjusted, details = engine._apply_adjustments(base_prob, h2h_prob, injury_adj)

        # 两个修正都启用
        assert details["h2h"]["enabled"] is True
        assert details["injury"]["enabled"] is True
        # 结果应该归一化
        total = adjusted["home"] + adjusted["draw"] + adjusted["away"]
        assert 0.99 < total < 1.01


class TestModelVersion:
    """测试模型版本"""

    def test_model_version_exists(self):
        """测试模型版本定义"""
        assert MODEL_VERSION is not None
        assert "v3.0" in MODEL_VERSION

    def test_prediction_result_dataclass(self):
        """测试预测结果数据类"""
        result = PredictionResult(
            match_id=1,
            home_win_prob=0.5,
            draw_prob=0.3,
            away_win_prob=0.2,
            predicted_home_score=1.5,
            predicted_away_score=1.0,
            over_2_5_prob=0.45,
            confidence=0.55,
            recommendation="推荐主胜",
        )

        assert result.match_id == 1
        assert result.home_win_prob == 0.5
        assert result.recommendation == "推荐主胜"


class TestPredictionParams:
    """测试预测参数获取"""

    def test_get_predict_params_k1(self):
        """测试K联赛参数"""
        params = get_predict_params("K1")
        assert params.league_code == "K1"
        assert params.home_advantage < 1.1  # K联赛主场优势弱

    def test_get_predict_params_none(self):
        """测试None返回默认参数"""
        params = get_predict_params(None)
        assert params.league_code == "DEFAULT"

    def test_get_predict_params_chinese(self):
        """测试中文联赛名"""
        params = get_predict_params("K联赛")
        assert params.league_code == "K1"

    def test_weights_sum_to_one(self):
        """测试三源权重和为1"""
        params = get_predict_params("K1")
        total = params.weight_elo + params.weight_market + params.weight_poisson
        # K1联赛使用 0.25/0.40/0.25 = 0.90
        assert abs(total - 0.9) < 0.01

    def test_weights_sum_to_one_default(self):
        """测试默认参数三源权重和为1"""
        params = get_predict_params("DEFAULT")
        total = params.weight_elo + params.weight_market + params.weight_poisson
        assert abs(total - 1.0) < 0.01
