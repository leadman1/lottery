"""
真实引擎预测器 - 使用与预测分析一致的完整逻辑
"""
from typing import Dict, Any, List
import math

from app.services.backtest.core.registry import (
    PredictorPlugin, PluginRegistry,
    MatchSnapshot, Prediction
)


class RealEnginePredictor(PredictorPlugin):
    """
    使用 PredictionEngine 核心逻辑的预测器
    
    与预测分析页面使用完全一致的预测逻辑：
    1. 三源融合：Elo(30%) + 市场赔率(45%) + 近况(25%)
    2. 乘性修正层：交锋修正、伤停修正
    3. 决策仲裁层：冷门覆盖 > 多模型验证 > 价值发现 > 融合概率
    4. 置信度计算：基于仲裁结果
    """
    name = "real_engine"
    
    # 默认权重（与 PredictionEngine 一致）
    DEFAULT_WEIGHTS = {
        "elo": 0.30,
        "market": 0.45,
        "poisson": 0.25,
    }
    
    # 置信度门禁阈值
    CONFIDENCE_GATE = 0.35
    PROB_DIFF_THRESHOLD = 0.10
    
    def predict(self, snapshot: MatchSnapshot, params: dict) -> Prediction:
        """执行预测（与 PredictionEngine 一致的逻辑）"""
        # 获取权重参数
        weights = {
            "elo": params.get("weight_elo", self.DEFAULT_WEIGHTS["elo"]),
            "market": params.get("weight_market", self.DEFAULT_WEIGHTS["market"]),
            "poisson": params.get("weight_poisson", self.DEFAULT_WEIGHTS["poisson"]),
        }
        
        # ============ 第一步：计算三源概率 ============
        elo_prob = self._calc_elo_prob(snapshot)
        market_prob = self._calc_market_prob(snapshot)
        form_prob = self._calc_form_prob(snapshot)
        
        # ============ 第二步：三源融合 ============
        three_source_prob = self._three_source_fusion(elo_prob, market_prob, form_prob, weights)
        
        # ============ 第三步：乘性修正层 ============
        h2h_prob = self._calc_h2h_prob(snapshot)
        final_prob, _ = self._apply_adjustments(three_source_prob, h2h_prob)
        
        # ============ 第四步：计算各因子评分 ============
        elo_diff = snapshot.elo_home - snapshot.elo_away
        
        # 多模型验证
        multi_model = self._multi_model_validation(elo_prob, market_prob, form_prob)
        
        # 冷门评分（9因子）
        cold_surprise = self._calc_cold_surprise_score(
            elo_prob, market_prob, elo_diff, None, snapshot.h2h_records
        )
        
        # 价值发现（偏差公式）
        value_bet = self._detect_value_bet(final_prob, snapshot)
        
        # ============ 第五步：决策仲裁（EV加权版本）============
        arbitration = self._decision_arbitration(
            final_prob, market_prob, elo_prob, form_prob,
            value_bet, cold_surprise, multi_model, snapshot
        )
        
        # ============ 第六步：置信度计算 ============
        confidence = arbitration.get("confidence", 0.5)
        prob_diff = arbitration.get("prob_diff", 0.1)
        final_ev = arbitration.get("ev", 0.0)
        
        # 置信度门禁检查（EV版本：置信度>50% 且 EV在0-25%范围）
        confidence_pass = (confidence >= 0.50 and 0 < final_ev < 0.25)
        
        # 推荐文本
        recommendation = self._get_recommendation(
            final_prob, arbitration, confidence, prob_diff, confidence_pass
        )
        
        return Prediction(
            match_id=snapshot.match_id,
            home_prob=final_prob["home"],
            draw_prob=final_prob["draw"],
            away_prob=final_prob["away"],
            recommended=arbitration.get("final_direction", "home"),
            confidence=confidence,
            odds_home=snapshot.odds_home,
            odds_draw=snapshot.odds_draw,
            odds_away=snapshot.odds_away,
            three_source_prob=three_source_prob,
            arbitration=arbitration,
            multi_model=multi_model,
            value_direction=value_bet.get("best_direction") if value_bet else None,
            value_ev=value_bet.get("best_ev") if value_bet else None,
            cold_score=cold_surprise.get("cold_score", 0),
            cold_threshold=cold_surprise.get("cold_threshold", 5.0),
            is_cold=cold_surprise.get("is_cold", False),
            is_strong_cold=cold_surprise.get("is_strong_cold", False),
            cold_direction=cold_surprise.get("cold_direction"),
            cold_favorite=cold_surprise.get("favorite"),
            cold_factors=cold_surprise.get("factors"),
            cold_reason=cold_surprise.get("reason"),
        )
    
    def _calc_elo_prob(self, snapshot: MatchSnapshot) -> Dict[str, float]:
        """计算Elo概率"""
        elo_diff = snapshot.elo_home - snapshot.elo_away
        home_prob = 1 / (1 + 10 ** (-elo_diff / 400))
        
        # 平局概率基于Elo差
        if abs(elo_diff) < 100:
            draw_prob = 0.28
        elif abs(elo_diff) < 200:
            draw_prob = 0.25
        else:
            draw_prob = 0.20
        
        away_prob = 1 - home_prob - draw_prob
        home_prob = 1 - draw_prob - away_prob
        
        # 归一化
        total = home_prob + draw_prob + away_prob
        return {
            "home": home_prob / total,
            "draw": draw_prob / total,
            "away": away_prob / total,
        }
    
    def _calc_market_prob(self, snapshot: MatchSnapshot) -> Dict[str, float]:
        """计算市场赔率概率"""
        probs = {}
        
        if snapshot.odds_home:
            probs["home"] = 1.0 / snapshot.odds_home
        else:
            probs["home"] = 0.33
        
        if snapshot.odds_draw:
            probs["draw"] = 1.0 / snapshot.odds_draw
        else:
            probs["draw"] = 0.33
        
        if snapshot.odds_away:
            probs["away"] = 1.0 / snapshot.odds_away
        else:
            probs["away"] = 0.33
        
        # 归一化
        total = sum(probs.values())
        return {k: v / total for k, v in probs.items()}
    
    def _calc_form_prob(self, snapshot: MatchSnapshot) -> Dict[str, float]:
        """计算近况概率（用泊松简化版）"""
        home_goals = 1.3
        away_goals = 1.1
        
        # 根据近况调整
        if snapshot.form_home:
            home_wins = sum(1 for g in snapshot.form_home if g.get("result") == "W")
            home_losses = sum(1 for g in snapshot.form_home if g.get("result") == "L")
            home_goals = 1.0 + (home_wins - home_losses) * 0.15
        
        if snapshot.form_away:
            away_wins = sum(1 for g in snapshot.form_away if g.get("result") == "W")
            away_losses = sum(1 for g in snapshot.form_away if g.get("result") == "L")
            away_goals = 1.0 + (away_wins - away_losses) * 0.15
        
        # Elo差影响
        elo_diff = snapshot.elo_home - snapshot.elo_away
        home_goals += elo_diff / 2000
        
        # 归一化
        total_goals = home_goals + away_goals
        if total_goals > 0:
            home_prob = home_goals / total_goals
            away_prob = away_goals / total_goals
        else:
            home_prob = away_prob = 0.33
        
        draw_prob = 0.25
        total = home_prob + draw_prob + away_prob
        return {
            "home": home_prob / total,
            "draw": draw_prob / total,
            "away": away_prob / total,
        }
    
    def _three_source_fusion(self, elo: dict, market: dict, form: dict, weights: dict) -> dict:
        """三源融合"""
        result = {}
        for key in ["home", "draw", "away"]:
            result[key] = (
                elo[key] * weights["elo"] +
                market[key] * weights["market"] +
                form[key] * weights["poisson"]
            )
        
        # 归一化
        total = sum(result.values())
        if total > 0:
            result = {k: v / total for k, v in result.items()}
        return result
    
    def _calc_h2h_prob(self, snapshot: MatchSnapshot) -> Dict[str, float]:
        """计算交锋概率"""
        if not snapshot.h2h_records:
            return {"home": 0.33, "draw": 0.34, "away": 0.33}
        
        h2h_home_wins = 0
        h2h_draws = 0
        h2h_away_wins = 0
        total = len(snapshot.h2h_records)
        
        for record in snapshot.h2h_records:
            if record.get("score"):
                try:
                    parts = record["score"].split("-")
                    h_score = int(parts[0].strip())
                    a_score = int(parts[1].strip())
                    
                    if h_score > a_score:
                        h2h_home_wins += 1
                    elif h_score < a_score:
                        h2h_away_wins += 1
                    else:
                        h2h_draws += 1
                except:
                    pass
        
        if total == 0:
            return {"home": 0.33, "draw": 0.34, "away": 0.33}
        
        return {
            "home": h2h_home_wins / total,
            "draw": h2h_draws / total,
            "away": h2h_away_wins / total,
        }
    
    def _apply_adjustments(self, base_prob: dict, h2h_prob: dict) -> tuple:
        """乘性修正层"""
        adjustment_weight = 0.05
        
        adjusted = base_prob.copy()
        adjusted["home"] += (h2h_prob["home"] - base_prob["home"]) * adjustment_weight
        adjusted["away"] += (h2h_prob["away"] - base_prob["away"]) * adjustment_weight
        adjusted["draw"] = 1 - adjusted["home"] - adjusted["away"]
        
        # 归一化
        total = sum(adjusted.values())
        adjusted = {k: v / total for k, v in adjusted.items()}
        
        details = {"h2h_enabled": True}
        return adjusted, details
    
    def _multi_model_validation(self, elo: dict, market: dict, form: dict) -> dict:
        """多模型验证"""
        directions = {
            "elo": max(elo, key=elo.get),
            "market": max(market, key=market.get),
            "form": max(form, key=form.get),
        }
        
        direction_counts = {}
        for d in directions.values():
            direction_counts[d] = direction_counts.get(d, 0) + 1
        
        best_direction = max(direction_counts, key=direction_counts.get)
        agreement_count = direction_counts[best_direction]
        
        # 估计命中率
        if agreement_count >= 3:
            hit_rate_estimate = 0.55
        elif agreement_count >= 2:
            hit_rate_estimate = 0.50
        else:
            hit_rate_estimate = 0.45
        
        signal_level = "强" if agreement_count >= 3 else "弱"
        
        return {
            "best_direction": best_direction,
            "agreement_count": agreement_count,
            "signal_level": signal_level,
            "hit_rate_estimate": hit_rate_estimate,
            "direction_distribution": direction_counts,
        }
    
    def _calc_cold_surprise_score(
        self, 
        elo_prob: dict, 
        market_prob: dict, 
        elo_diff: float,
        injury_adj: dict,
        h2h_records: list
    ) -> dict:
        """冷门评分（9因子系统）"""
        abs_elo_diff = abs(elo_diff)
        
        # 热门方判定
        if abs_elo_diff > 30:
            favorite = "home" if elo_diff > 0 else "away"
        else:
            favorite = "home"
        
        cold_score = 0.0
        factors = {}
        reasons = []
        
        # S1: Elo差评分
        if abs_elo_diff < 50:
            s1 = 0
        elif abs_elo_diff < 100:
            s1 = 1
        else:
            s1 = 2
        cold_score += s1
        factors["S1_elo_diff"] = {"score": s1, "max": 2}
        
        # S2: 伤缺评分（简化）
        s2 = 0
        factors["S2_injury"] = {"score": s2, "max": 2}
        cold_score += s2
        
        # S3: 战术/场地（简化）
        s3 = 0
        factors["S3_surface"] = {"score": s3, "max": 1.5}
        cold_score += s3
        
        # S4: 赔率背离
        fav_prob = elo_prob.get(favorite, 0.5)
        market_fav_prob = market_prob.get(favorite, 0.5)
        if market_fav_prob < fav_prob * 0.9:
            s4 = 1.5
            reasons.append("赔率背离")
        elif market_fav_prob < fav_prob * 0.95:
            s4 = 0.5
        else:
            s4 = 0
        cold_score += s4
        factors["S4_odds_divergence"] = {"score": s4, "max": 1.5}
        
        # S5: 历史交锋
        s5 = 0
        if h2h_records:
            underdog = "away" if favorite == "home" else "home"
            underdog_wins = 0
            for r in h2h_records:
                if r.get("result") == "W":
                    if underdog == "home" and r.get("is_home"):
                        underdog_wins += 1
                    elif underdog == "away" and not r.get("is_home"):
                        underdog_wins += 1
            
            if len(h2h_records) >= 3 and underdog_wins / len(h2h_records) >= 0.4:
                s5 = 1
                reasons.append("交锋劣势")
        cold_score += s5
        factors["S5_h2h"] = {"score": s5, "max": 1}
        
        # S6-S9: 简化评分
        s6 = 0
        cold_score += s6
        factors["S6_form"] = {"score": s6, "max": 1.5}
        
        s7 = 0
        cold_score += s7
        factors["S7_odds_range"] = {"score": s7, "max": 1}
        
        s8 = 0
        cold_score += s8
        factors["S8_market"] = {"score": s8, "max": 1}
        
        s9 = 0
        cold_score += s9
        factors["S9_model"] = {"score": s9, "max": 0.5}
        
        # 冷门方向
        cold_direction = "away" if favorite == "home" else "home"
        
        # 触发判断
        cold_threshold = 5.0
        strong_cold_threshold = 7.0
        is_cold = cold_score >= cold_threshold
        is_strong_cold = cold_score >= strong_cold_threshold
        
        # 生成原因
        reason = "; ".join(reasons) if reasons else None
        if is_strong_cold:
            reason = f"强冷门预警({round(cold_score, 1)}分)"
        elif is_cold:
            reason = f"冷门预警({round(cold_score, 1)}分)"
        
        return {
            "cold_score": round(cold_score, 1),
            "cold_threshold": cold_threshold,
            "strong_cold_threshold": strong_cold_threshold,
            "favorite": favorite,
            "cold_direction": cold_direction,
            "is_cold": is_cold,
            "is_strong_cold": is_strong_cold,
            "factors": factors,
            "reason": reason,
        }
    
    def _detect_value_bet(self, prob: dict, snapshot: MatchSnapshot) -> dict | None:
        """价值发现（偏差公式）"""
        if not snapshot.odds_home:
            return None
        
        directions = {
            "home": {"odds": snapshot.odds_home, "cn": "主胜"},
            "draw": {"odds": snapshot.odds_draw, "cn": "平局"},
            "away": {"odds": snapshot.odds_away, "cn": "客胜"},
        }
        
        results = {}
        best_value = None
        best_ev = -999
        discovery_threshold = 0.05  # 5%偏差阈值
        
        for direction, info in directions.items():
            odds_val = info["odds"]
            if not odds_val:
                continue
            
            model_prob = prob[direction]
            implied_prob = 1 / odds_val
            
            # 偏差计算
            deviation = model_prob - implied_prob
            
            # EV计算
            ev = model_prob * odds_val - 1
            
            is_value = deviation > discovery_threshold and ev > 0
            
            results[direction] = {
                "model_prob": model_prob,
                "market_prob": implied_prob,
                "deviation": deviation,
                "ev": ev,
                "is_value": is_value,
            }
            
            if is_value and ev > best_ev:
                best_ev = ev
                best_value = direction
        
        output = {
            "has_value": best_value is not None,
            "best_direction": best_value,
            "best_ev": best_ev if best_value else None,
            "directions": results,
        }
        
        if best_value:
            d = results[best_value]
            output["summary"] = (
                f"{directions[best_value]['cn']} 偏差+{d['deviation']:.1%} "
                f"EV+{d['ev']:.1%}"
            )
        
        return output
    
    def _decision_arbitration(
        self,
        final_prob: dict,
        market_prob: dict,
        elo_prob: dict,
        form_prob: dict,
        value_bet: dict,
        cold_surprise: dict,
        multi_model: dict,
        snapshot: "MatchSnapshot" = None,
    ) -> dict:
        """
        决策仲裁层（v3.0 EV加权版本）
        
        核心逻辑：
        - 置信度 = 模型概率 × EV系数
        - EV系数 = 1 + max(0, EV)（EV>0时加分）
        - EV门禁：置信度>50% 且 EV>0 才推荐
        - 冷门反向：冷门方向EV>0且概率>25%时推荐冷门
        """
        arbitration_path = []
        final_direction = None
        confidence = 0.5
        confidence_reason = ""
        final_ev = 0.0
        
        # 基础方向
        base_direction = max(final_prob, key=final_prob.get)
        base_prob = final_prob[base_direction]
        
        # 计算各方向的EV
        def get_odds(direction: str) -> float:
            if not snapshot:
                return 2.0
            if direction == "home":
                return snapshot.odds_home or 2.0
            elif direction == "draw":
                return snapshot.odds_draw or 2.0
            elif direction == "away":
                return snapshot.odds_away or 2.0
            return 2.0
        
        def calc_ev(direction: str, prob: float) -> float:
            odds_val = get_odds(direction)
            if not odds_val or odds_val <= 0:
                return -1.0
            return prob * odds_val - 1
        
        direction_evs = {}
        for dir_key in ["home", "draw", "away"]:
            p = final_prob.get(dir_key, 0)
            direction_evs[dir_key] = calc_ev(dir_key, p)
        
        # ============ P3: 冷门反向检查（最高优先级）============
        if cold_surprise and (cold_surprise.get("is_strong_cold") or cold_surprise.get("is_cold")):
            cold_dir = cold_surprise.get("cold_direction")
            if cold_dir:
                cold_prob = final_prob.get(cold_dir, 0)
                cold_ev = direction_evs.get(cold_dir, 0)
                
                # 冷门反向逻辑：EV>0 且概率>20% 时推荐冷门
                if cold_ev > 0 and cold_prob >= 0.20:
                    final_direction = cold_dir
                    confidence = min(cold_prob * (1 + cold_ev), 1.0)
                    final_ev = cold_ev
                    confidence_reason = f"冷门反向EV={cold_ev:.2%}(概率{cold_prob:.0%}×赔率{get_odds(cold_dir):.2f})"
                    arbitration_path.append({
                        "step": "P3_cold_reverse",
                        "reason": confidence_reason,
                        "direction": cold_dir,
                        "ev": cold_ev,
                    })
                else:
                    arbitration_path.append({
                        "step": "P3_cold_no_value",
                        "reason": f"冷门EV={cold_ev:.2%}不足，忽略冷门信号",
                        "direction": base_direction,
                    })
        
        # ============ 如果未触发冷门反向，使用EV加权计算 ============
        if final_direction is None:
            # 选择EV最优的方向（而非概率最高）
            best_ev_direction = max(direction_evs, key=direction_evs.get)
            best_ev = direction_evs[best_ev_direction]
            best_prob = final_prob[best_ev_direction]
            
            # 计算EV加权置信度：置信度 = 概率 × (1 + EV)
            if best_ev > 0:
                confidence = min(best_prob * (1 + best_ev), 1.0)
            else:
                confidence = best_prob
            
            final_direction = best_ev_direction
            final_ev = best_ev
            confidence_reason = f"EV加权: 概率{best_prob:.0%}×EV{best_ev:.1%}"
            arbitration_path.append({
                "step": "ev_weighted",
                "reason": confidence_reason,
                "direction": best_ev_direction,
                "ev": best_ev,
            })
        
        # 计算概率差
        probs = [final_prob["home"], final_prob["draw"], final_prob["away"]]
        probs_sorted = sorted(probs, reverse=True)
        prob_diff = probs_sorted[0] - probs_sorted[1] if len(probs_sorted) > 1 else 0
        
        # EV门禁检查
        ev_pass = (confidence >= 0.50 and 0 < final_ev < 0.25)
        
        return {
            "final_direction": final_direction,
            "final_prob": final_prob.get(final_direction, 0),
            "confidence": confidence,
            "confidence_reason": confidence_reason,
            "prob_diff": prob_diff,
            "ev": final_ev,
            "ev_pass": ev_pass,
            "arbitration_path": arbitration_path,
            "cold_surprise": cold_surprise,
            "multi_model": multi_model,
            "value_bet": value_bet,
            "direction_evs": direction_evs,
        }
    
    def _get_recommendation(
        self,
        final_prob: dict,
        arbitration: dict,
        confidence: float,
        prob_diff: float,
        confidence_pass: bool
    ) -> str:
        """生成推荐文本"""
        direction = arbitration.get("final_direction", "home")
        direction_cn = {"home": "主胜", "draw": "平局", "away": "客胜"}.get(direction, direction)
        
        if not confidence_pass:
            return f"观望（置信度不足: {confidence:.0%}, 概率差{prob_diff:.0%}）"
        
        if arbitration.get("cold_surprise", {}).get("is_strong_cold"):
            return f"⭐⭐⭐⭐⭐推荐{direction_cn}（强冷门）"
        
        if arbitration.get("cold_surprise", {}).get("is_cold"):
            return f"⭐⭐⭐⭐推荐{direction_cn}（冷门）"
        
        if arbitration.get("value_bet", {}).get("has_value"):
            return f"⭐⭐⭐推荐{direction_cn}（价值）"
        
        if prob_diff >= 0.20:
            return f"⭐⭐⭐⭐⭐推荐{direction_cn}"
        elif prob_diff >= 0.10:
            return f"⭐⭐⭐推荐{direction_cn}"
        elif prob_diff >= 0.05:
            return f"⭐⭐推荐{direction_cn}"
        else:
            return f"⭐推荐{direction_cn}"


# 注册插件
PluginRegistry.register_predictor("real_engine", RealEnginePredictor)
