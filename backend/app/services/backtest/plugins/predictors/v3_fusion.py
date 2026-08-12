"""
v3.0三源融合预测器插件
"""
from typing import Dict, Any

from app.services.backtest.core.registry import (
    PredictorPlugin, PluginRegistry, 
    MatchSnapshot, Prediction
)


class V3FusionPredictor(PredictorPlugin):
    """
    v3.0三源融合预测器
    
    融合三个概率来源：
    - Elo基线概率
    - 市场赔率概率
    - 泊松分布概率（简化版）
    
    叠加修正层：
    - 交锋修正
    - 近况修正
    """
    name = "v3_fusion"
    
    # 默认权重
    DEFAULT_WEIGHTS = {
        "elo": 0.30,
        "market": 0.45,
        "poisson": 0.25,
    }
    
    def predict(self, snapshot: MatchSnapshot, params: dict) -> Prediction:
        """执行预测"""
        # 获取参数
        weights = {
            "elo": params.get("weight_elo", self.DEFAULT_WEIGHTS["elo"]),
            "market": params.get("weight_market", self.DEFAULT_WEIGHTS["market"]),
            "poisson": params.get("weight_poisson", self.DEFAULT_WEIGHTS["poisson"]),
        }
        
        # 1. 计算Elo概率
        elo_prob = self._calc_elo_prob(snapshot)
        
        # 2. 计算市场概率
        market_prob = self._calc_market_prob(snapshot)
        
        # 3. 计算泊松概率（简化版）
        poisson_prob = self._calc_poisson_prob(snapshot)
        
        # 4. 三源融合
        three_source = {
            "home": (
                elo_prob["home"] * weights["elo"] +
                market_prob["home"] * weights["market"] +
                poisson_prob["home"] * weights["poisson"]
            ),
            "draw": (
                elo_prob["draw"] * weights["elo"] +
                market_prob["draw"] * weights["market"] +
                poisson_prob["draw"] * weights["poisson"]
            ),
            "away": (
                elo_prob["away"] * weights["elo"] +
                market_prob["away"] * weights["market"] +
                poisson_prob["away"] * weights["poisson"]
            ),
        }
        
        # 归一化
        total = sum(three_source.values())
        if total > 0:
            three_source = {k: v / total for k, v in three_source.items()}
        
        # 5. 应用交锋修正（简化）
        adjusted = self._apply_h2h_adjustment(three_source, snapshot)
        
        # 6. 确定推荐方向
        recommended = max(adjusted, key=adjusted.get)
        
        # 7. 计算置信度
        probs = sorted(adjusted.values(), reverse=True)
        prob_diff = probs[0] - probs[1] if len(probs) > 1 else 0
        confidence = probs[0] * 0.7 + prob_diff * 0.3
        
        # 8. 价值分析
        value_direction, value_ev = self._analyze_value(adjusted, snapshot)
        
        # 9. 冷门评分（9因子系统）
        cold_result = self._calc_cold_surprise_score(
            elo_prob=elo_prob,
            market_prob=market_prob,
            snapshot=snapshot
        )
        
        return Prediction(
            match_id=snapshot.match_id,
            home_prob=adjusted["home"],
            draw_prob=adjusted["draw"],
            away_prob=adjusted["away"],
            recommended=recommended,
            confidence=confidence,
            odds_home=snapshot.odds_home,
            odds_draw=snapshot.odds_draw,
            odds_away=snapshot.odds_away,
            three_source_prob=three_source,
            value_direction=value_direction,
            value_ev=value_ev,
            # 冷门评分
            cold_score=cold_result["cold_score"],
            cold_threshold=cold_result["cold_threshold"],
            is_cold=cold_result["is_cold"],
            is_strong_cold=cold_result["is_strong_cold"],
            cold_direction=cold_result["cold_direction"],
            cold_favorite=cold_result["favorite"],
            cold_factors=cold_result["factors"],
            cold_reason=cold_result.get("reason"),
        )
    
    def _calc_elo_prob(self, snapshot: MatchSnapshot) -> Dict[str, float]:
        """计算Elo概率"""
        elo_diff = snapshot.elo_home - snapshot.elo_away
        
        # 使用Elo公式转换
        home_prob = 1 / (1 + 10 ** (-elo_diff / 400))
        
        # 简化：平局概率基于Elo差
        if abs(elo_diff) < 100:
            draw_prob = 0.28
        elif abs(elo_diff) < 200:
            draw_prob = 0.25
        else:
            draw_prob = 0.20
        
        # 归一化
        away_prob = 1 - home_prob - draw_prob
        home_prob = 1 - draw_prob - away_prob
        
        # 简化计算
        home_win_rate = 1 / (1 + 10 ** (-elo_diff / 400))
        # 假设平局概率为固定值
        draw_rate = 0.25
        away_win_rate = 1 - home_win_rate - draw_rate
        
        # 归一化
        total = home_win_rate + draw_rate + away_win_rate
        return {
            "home": home_win_rate / total,
            "draw": draw_rate / total,
            "away": away_win_rate / total,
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
    
    def _calc_poisson_prob(self, snapshot: MatchSnapshot) -> Dict[str, float]:
        """计算泊松分布概率（简化版）"""
        # 基于近况估算lambda
        home_goals = 1.3  # 默认
        away_goals = 1.1
        
        # 根据近况调整
        if snapshot.form_home:
            home_wins = sum(1 for g in snapshot.form_home if g["result"] == "W")
            home_losses = sum(1 for g in snapshot.form_home if g["result"] == "L")
            home_goals = 1.0 + (home_wins - home_losses) * 0.15
        
        if snapshot.form_away:
            away_wins = sum(1 for g in snapshot.form_away if g["result"] == "W")
            away_losses = sum(1 for g in snapshot.form_away if g["result"] == "L")
            away_goals = 1.0 + (away_wins - away_losses) * 0.15
        
        # 简化：使用预期进球差异
        elo_diff = snapshot.elo_home - snapshot.elo_away
        home_goals += elo_diff / 2000  # Elo差影响
        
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
    
    def _apply_h2h_adjustment(
        self, 
        base_prob: Dict[str, float],
        snapshot: MatchSnapshot
    ) -> Dict[str, float]:
        """应用交锋修正"""
        if not snapshot.h2h_records:
            return base_prob
        
        # 统计交锋结果
        h2h_home_wins = 0
        h2h_draws = 0
        h2h_away_wins = 0
        total = len(snapshot.h2h_records)
        
        for record in snapshot.h2h_records:
            # 解析比分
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
            return base_prob
        
        # 计算交锋修正因子
        h2h_home_rate = h2h_home_wins / total
        h2h_away_rate = h2h_away_wins / total
        
        # 调整幅度
        adjustment_weight = 0.05
        
        adjusted = base_prob.copy()
        adjusted["home"] += (h2h_home_rate - base_prob["home"]) * adjustment_weight
        adjusted["away"] += (h2h_away_rate - base_prob["away"]) * adjustment_weight
        adjusted["draw"] = 1 - adjusted["home"] - adjusted["away"]
        
        # 归一化
        total = sum(adjusted.values())
        return {k: v / total for k, v in adjusted.items()}
    
    def _analyze_value(
        self, 
        prob: Dict[str, float],
        snapshot: MatchSnapshot
    ) -> tuple:
        """分析价值投注"""
        if not snapshot.odds_home:
            return None, None
        
        odds_map = {
            "home": snapshot.odds_home,
            "draw": snapshot.odds_draw,
            "away": snapshot.odds_away,
        }
        
        best_ev = 0
        best_direction = None
        
        for direction in ["home", "draw", "away"]:
            p = prob[direction]
            odds = odds_map.get(direction)
            if odds and odds > 0:
                ev = p * odds - 1
                if ev > best_ev:
                    best_ev = ev
                    best_direction = direction
        
        return best_direction, best_ev if best_ev > 0.03 else None
    
    def _calc_cold_surprise_score(
        self,
        elo_prob: Dict[str, float],
        market_prob: Dict[str, float],
        snapshot: MatchSnapshot
    ) -> Dict[str, Any]:
        """
        冷门概率评分（9因子系统 v3.0）
        
        评估冷门风险，热门方Elo更高的一方
        
        因子体系：
        - S1: Elo差评分（热门方优势越明显冷门概率越低）
        - S2: 核心伤缺评分（仅当热门方有核心缺阵时计分）
        - S3: 战术克制/场地因素
        - S4: 赔率背离（热门方赔率上升=冷门信号）
        - S5: 历史交锋（受让方H2H占优=冷门信号）
        - S6: 近况反差（受让方近期状态好）
        - S7: 赔率区间（高赔方是否有价值）
        - S8: 市场预期（市场是否更看好受让方）
        - S9: 模型一致性（多模型是否指向冷门）
        
        Returns:
            冷门评分结果，包含总分和触发状态
        """
        elo_diff = snapshot.elo_home - snapshot.elo_away
        
        # 热门方判定：Elo差>30时Elo高者为热门，否则主场为热门
        if elo_diff > 30:
            favorite = "home"
        elif elo_diff < -30:
            favorite = "away"
        else:
            favorite = "home"  # 默认主场
        
        cold_score = 0.0
        factors = {}
        reasons = []
        
        # ============ S1: Elo差评分（热门方优势越明显冷门概率越低）===========
        abs_elo_diff = abs(elo_diff)
        if abs_elo_diff < 50:
            s1 = 0
        elif abs_elo_diff < 100:
            s1 = 1
        else:
            s1 = 2
        cold_score += s1
        factors["S1_elo_diff"] = {"score": s1, "max": 2, "desc": "Elo差"}
        
        # ============ S2: 核心伤缺评分 ============
        s2 = 0
        fav_injuries = 0
        if hasattr(snapshot, 'injuries') and snapshot.injuries:
            fav_key = f"{favorite}_injuries"
            if fav_key in snapshot.injuries:
                fav_injuries = len(snapshot.injuries[fav_key])
            
            if favorite == "home":
                underdog_injuries = len(snapshot.injuries.get("away_injuries", []))
            else:
                underdog_injuries = len(snapshot.injuries.get("home_injuries", []))
            
            if fav_injuries >= 2:
                s2 = 2
                reasons.append(f"热门方伤缺{fav_injuries}人")
            elif fav_injuries == 1:
                s2 = 1
                reasons.append("热门方伤缺1人")
            
            # 如果受让方伤停反而更多，冷门概率降低
            if underdog_injuries > fav_injuries:
                s2 = max(0, s2 - 1)
        
        cold_score += s2
        factors["S2_injury"] = {"score": s2, "max": 2, "fav_count": fav_injuries, "desc": "伤缺"}
        
        # ============ S3: 战术克制/场地因素 ============
        s3 = 0
        # 暂未启用，留空扩展
        cold_score += s3
        factors["S3_surface"] = {"score": s3, "max": 1.5, "desc": "战术/场地"}
        
        # ============ S4: 赔率背离（热门方赔率上升=冷门信号）===========
        favorite_prob = elo_prob.get(favorite, 0.5)
        market_fav_prob = market_prob.get(favorite, 0.5)
        if market_fav_prob < favorite_prob * 0.9:
            s4 = 1.5
            reasons.append("赔率背离")
        elif market_fav_prob < favorite_prob * 0.95:
            s4 = 0.5
        else:
            s4 = 0
        cold_score += s4
        factors["S4_odds_divergence"] = {"score": s4, "max": 1.5, "desc": "赔率背离"}
        
        # ============ S5: 历史交锋（受让方H2H占优=冷门信号）===========
        s5 = 0
        if snapshot.h2h_records:
            underdog = "away" if favorite == "home" else "home"
            underdog_wins = 0
            for r in snapshot.h2h_records:
                if r.get("result") == "W":
                    if underdog == "home" and r.get("is_home"):
                        underdog_wins += 1
                    elif underdog == "away" and not r.get("is_home"):
                        underdog_wins += 1
            
            if len(snapshot.h2h_records) >= 3:
                if underdog_wins / len(snapshot.h2h_records) >= 0.4:
                    s5 = 1
                    reasons.append("交锋劣势")
        cold_score += s5
        factors["S5_h2h"] = {"score": s5, "max": 1, "desc": "交锋记录"}
        
        # ============ S6: 近况反差（受让方近期状态好=冷门信号）===========
        s6 = 0
        underdog = "away" if favorite == "home" else "home"
        underdog_form = snapshot.form_away if underdog == "away" else snapshot.form_home
        favorite_form = snapshot.form_home if favorite == "home" else snapshot.form_away
        
        if underdog_form and favorite_form and len(underdog_form) >= 3 and len(favorite_form) >= 3:
            underdog_wins = sum(1 for g in underdog_form if g.get("result") == "W")
            favorite_wins = sum(1 for g in favorite_form if g.get("result") == "W")
            underdog_rate = underdog_wins / len(underdog_form)
            favorite_rate = favorite_wins / len(favorite_form)
            
            # 受让方近期胜率明显高于热门方
            if underdog_rate > favorite_rate + 0.2:
                s6 = 1.5
                reasons.append("近况反差")
            elif underdog_rate > favorite_rate + 0.1:
                s6 = 0.75
        cold_score += s6
        factors["S6_form"] = {"score": s6, "max": 1.5, "desc": "近况反差"}
        
        # ============ S7: 赔率区间（高赔方是否有价值）===========
        s7 = 0
        underdog_odds = snapshot.odds_away if favorite == "home" else snapshot.odds_home
        if underdog_odds:
            if underdog_odds >= 3.0:
                s7 = 1.0  # 高赔区间
            elif underdog_odds >= 2.5:
                s7 = 0.5
        cold_score += s7
        factors["S7_odds_range"] = {"score": s7, "max": 1, "desc": "赔率区间"}
        
        # ============ S8: 市场预期（市场是否更看好受让方）===========
        s8 = 0
        underdog_prob_market = market_prob.get(underdog, 0)
        underdog_prob_model = elo_prob.get(underdog, 0)
        # 市场比模型更看好受让方
        if underdog_prob_market > underdog_prob_model * 1.1:
            s8 = 1.0
            reasons.append("市场看冷")
        cold_score += s8
        factors["S8_market"] = {"score": s8, "max": 1, "desc": "市场预期"}
        
        # ============ S9: 模型一致性（多模型是否指向冷门）===========
        # 简化版：检查三源模型是否一致指向热门
        s9 = 0
        model_directions = {
            "elo": max(elo_prob, key=elo_prob.get),
            "market": max(market_prob, key=market_prob.get),
        }
        
        # 如果多个模型指向热门方，且热门方赔率较低（<2.0），可能存在风险
        hot_count = sum(1 for d in model_directions.values() if d == favorite)
        favorite_odds = snapshot.odds_home if favorite == "home" else snapshot.odds_away
        if favorite_odds and favorite_odds < 1.8 and hot_count >= 2:
            s9 = 0.5  # 多模型一致但热门赔率低
        cold_score += s9
        factors["S9_model"] = {"score": s9, "max": 0.5, "desc": "模型一致性"}
        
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
            reason = f"强冷门预警({round(cold_score, 1)}分)" + (f": {reason}" if reason else "")
        elif is_cold:
            reason = f"冷门预警({round(cold_score, 1)}分)" + (f": {reason}" if reason else "")
        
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


# 注册插件
PluginRegistry.register_predictor("v3_fusion", V3FusionPredictor)
