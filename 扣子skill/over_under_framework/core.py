"""
核心模型实现 - 通用大小球模型框架 v1.0
4模型集成: 泊松 / Elo进失球 / 赛季基线 / 近期形态
"""
from collections import defaultdict
from scipy.stats import poisson, nbinom
from typing import Optional, Tuple, Dict, List


class ModelPoisson:
    """模型1: 泊松(球队λ) - 基于球队攻防能力预测大小球"""
    
    def __init__(self, params, matches: List[dict]):
        self.params = params
        self.all_matches = matches
    
    def _running_league_avg(self, date: str):
        hg, ag = [], []
        for m in self.all_matches:
            if m["match_date"] < date:
                hg.append(m["score_home"])
                ag.append(m["score_away"])
        if not hg:
            return self.params.avg_goals_league / 2, self.params.avg_goals_league / 2
        return sum(hg) / len(hg), sum(ag) / len(ag)
    
    def _team_rolling_stats(self, team: str, date: str):
        hg, ag, hga, aga = [], [], [], []
        for m in self.all_matches:
            if m["match_date"] >= date:
                continue
            if m["home_team"] == team:
                hg.append(m["score_home"])
                hga.append(m["score_away"])
            if m["away_team"] == team:
                ag.append(m["score_away"])
                aga.append(m["score_home"])
        return (
            sum(hg) / max(len(hg), 1), sum(ag) / max(len(ag), 1),
            sum(hga) / max(len(hga), 1), sum(aga) / max(len(aga), 1),
            len(hg) + len(ag)
        )
    
    def predict(self, home_team: str, away_team: str, date: str) -> Tuple[Optional[str], float]:
        p = self.params
        l_hg, l_ag = self._running_league_avg(date)
        h_hg, h_ag, h_hga, h_aga, h_g = self._team_rolling_stats(home_team, date)
        a_hg, a_ag, a_hga, a_aga, a_g = self._team_rolling_stats(away_team, date)
        
        if h_g < p.poisson_min_games or a_g < p.poisson_min_games:
            l_home, l_away = l_ag, l_ag
        else:
            att_h = h_hg / max(l_hg, 0.01)
            def_w = a_aga / max(l_ag, 0.01)
            att_a = a_ag / max(l_ag, 0.01)
            def_h = h_hga / max(l_hg, 0.01)
            l_home = l_hg * max(att_h, p.poisson_att_def_min) * max(def_w, p.poisson_att_def_min)
            l_away = l_ag * max(att_a, p.poisson_att_def_min) * max(def_h, p.poisson_att_def_min)
        
        prob = 1.0
        for gh in range(0, 5):
            for ga in range(0, 5):
                if gh + ga <= 2:
                    prob -= poisson.pmf(gh, l_home) * poisson.pmf(ga, l_away)
        prob = max(0.05, min(0.95, prob))
        return ("over" if prob >= 0.5 else "under"), prob


class ModelEloGoals:
    """模型2: Elo进失球 - 滚动Elo差值→总进球映射"""
    
    def __init__(self, params, matches: List[dict]):
        self.params = params
        self.all_matches = matches
        self.elo_goal_tracker: Dict[int, List[float]] = defaultdict(list)
        self._precompute_elo()
    
    def _precompute_elo(self):
        """预计算所有比赛的Elo评级"""
        elo = {}
        self.match_elos = {}
        p = self.params
        sorted_m = sorted(self.all_matches, key=lambda x: (x["match_date"], x["match_id"]))
        
        for m in sorted_m:
            ht, at = m["home_team"], m["away_team"]
            if ht not in elo:
                elo[ht] = 1500
            if at not in elo:
                elo[at] = 1500
            he, ae = elo[ht], elo[at]
            self.match_elos[m["match_id"]] = (he, ae, m["match_date"])
            
            dr = (he + p.elo_home_adv) - ae
            exp_h = 1.0 / (1.0 + 10.0 ** (-dr / 400.0))
            exp_a = 1.0 - exp_h
            
            sh, sa = m["score_home"], m["score_away"]
            if sh > sa:
                ah, aa = 1.0, 0.0
            elif sh == sa:
                ah, aa = 0.5, 0.5
            else:
                ah, aa = 0.0, 1.0
            
            elo[ht] = he + p.elo_k * (ah - exp_h)
            elo[at] = ae + p.elo_k * (aa - exp_a)
    
    def get_elo_diff(self, match_id: int) -> Optional[float]:
        """获取比赛时的Elo差值"""
        if match_id not in self.match_elos:
            return None
        he, ae, _ = self.match_elos[match_id]
        return he - ae
    
    def update_goal_mapping(self, match_id: int, total_goals: int):
        """用比赛实际结果更新Elo→进球映射(滚动增量,无数据泄漏)"""
        if match_id not in self.match_elos:
            return
        he, ae, _ = self.match_elos[match_id]
        ed = he - ae
        p = self.params
        bucket = round(ed / p.elo_bucket_size) * p.elo_bucket_size
        self.elo_goal_tracker[bucket].append(total_goals)
    
    def predict(self, match_id: int) -> Tuple[Optional[str], Optional[float], Optional[float]]:
        """使用当前(历史)映射预测"""
        p = self.params
        ed = self.get_elo_diff(match_id)
        if ed is None:
            return None, None, None
        
        bucket = round(ed / p.elo_bucket_size) * p.elo_bucket_size
        
        if bucket in self.elo_goal_tracker:
            vals = self.elo_goal_tracker[bucket]
            if len(vals) >= p.elo_min_samples:
                exp_g = sum(vals) / len(vals)
                return ("over" if exp_g > 2.5 else "under"), exp_g, ed
        
        candidates = [
            (abs(k - bucket), k)
            for k, v in self.elo_goal_tracker.items()
            if len(v) >= p.elo_min_samples
        ]
        if candidates:
            _, nearest = min(candidates)
            vals = self.elo_goal_tracker[nearest]
            exp_g = sum(vals) / len(vals)
            return ("over" if exp_g > 2.5 else "under"), exp_g, ed
        
        return None, None, None


class ModelSeasonBaseline:
    """模型3: 赛季基线 - 球队赛季滚动大球率"""
    
    def __init__(self, params, matches: List[dict]):
        self.params = params
        self.all_matches = matches
        self._precompute()
    
    def _precompute(self):
        """预计算每场比赛时的赛季基线"""
        from collections import defaultdict
        sorted_m = sorted(self.all_matches, key=lambda x: (x["match_date"], x["match_id"]))
        team_season_over = defaultdict(lambda: defaultdict(list))
        self.baselines = {}
        p = self.params
        
        for m in sorted_m:
            ht, at, dt, mid = m["home_team"], m["away_team"], m["match_date"], m["match_id"]
            season = m["season"]
            total_g = m["score_home"] + m["score_away"]
            is_over = 1 if total_g > 2.5 else 0
            
            h_over = team_season_over[ht].get(season, [])
            a_over = team_season_over[at].get(season, [])
            
            h_rate = sum(h_over) / len(h_over) if len(h_over) >= p.baseline_min_games else None
            a_rate = sum(a_over) / len(a_over) if len(a_over) >= p.baseline_min_games else None
            
            self.baselines[mid] = {
                "h_rate": h_rate, "a_rate": a_rate,
                "h_games": len(h_over), "a_games": len(a_over)
            }
            
            team_season_over[ht][season].append(is_over)
            team_season_over[at][season].append(is_over)
    
    def predict(self, match_id: int) -> Tuple[Optional[str], float]:
        if match_id not in self.baselines:
            return None, 0.5
        bl = self.baselines[match_id]
        h_rate = bl["h_rate"]
        a_rate = bl["a_rate"]
        if h_rate is None and a_rate is None:
            return None, 0.5
        if h_rate is None:
            combined = a_rate
        elif a_rate is None:
            combined = h_rate
        else:
            combined = (h_rate + a_rate) / 2
        return ("over" if combined >= 0.5 else "under"), combined


class ModelRecentForm:
    """模型4: 近期形态 - 球队近N场大球率"""
    
    def __init__(self, params, matches: List[dict]):
        self.params = params
        self.all_matches = matches
    
    def predict(self, home_team: str, away_team: str, date: str) -> Tuple[Optional[str], float]:
        p = self.params
        home_ou, away_ou = [], []
        
        for m in self.all_matches:
            if m["match_date"] >= date:
                continue
            if m["home_team"] == home_team or m["away_team"] == home_team:
                home_ou.append(1 if (m["score_home"] + m["score_away"]) > 2.5 else 0)
            if m["home_team"] == away_team or m["away_team"] == away_team:
                away_ou.append(1 if (m["score_home"] + m["score_away"]) > 2.5 else 0)
        
        home_ou = home_ou[-p.form_n_games:] if len(home_ou) > p.form_n_games else home_ou
        away_ou = away_ou[-p.form_n_games:] if len(away_ou) > p.form_n_games else away_ou
        
        if not home_ou and not away_ou:
            return None, 0.5
        
        rate_h = sum(home_ou) / max(len(home_ou), 1) if home_ou else 0.5
        rate_a = sum(away_ou) / max(len(away_ou), 1) if away_ou else 0.5
        combined = rate_h * p.form_team_weight + rate_a * (1 - p.form_team_weight)
        return ("over" if combined >= 0.5 else "under"), combined


class OverUnderPredictor:
    """
    大小球集成预测器 - 4模型投票
    
    使用方式:
        from over_under_framework import OverUnderPredictor, SWE_PARAMS
        predictor = OverUnderPredictor(SWE_PARAMS, all_matches)
        predictions = predictor.predict_all()  # 全量回测
        result = predictor.predict_match(home, away, date, match_id)  # 单场
    """
    
    def __init__(self, params, matches: List[dict]):
        self.params = params
        self.matches = matches
        self.m1 = ModelPoisson(params, matches)
        self.m2 = ModelEloGoals(params, matches)
        self.m3 = ModelSeasonBaseline(params, matches)
        self.m4 = ModelRecentForm(params, matches)
    
    def predict_match(self, home_team: str, away_team: str, date: str,
                      match_id: int, actual_goals: int = None) -> dict:
        """单场比赛预测"""
        d1, p1 = self.m1.predict(home_team, away_team, date)
        d2, p2, ed = self.m2.predict(match_id)
        d3, p3 = self.m3.predict(match_id)
        d4, p4 = self.m4.predict(home_team, away_team, date)
        
        preds = []
        if d1: preds.append(("泊松", d1, p1))
        if d2: preds.append(("Elo进失球", d2, p2 if p2 else 0))
        if d3: preds.append(("赛季基线", d3, p3 if p3 else 0))
        if d4: preds.append(("近期形态", d4, p4 if p4 else 0))
        
        n_over = sum(1 for _, d, _ in preds if d == "over")
        n_under = sum(1 for _, d, _ in preds if d == "under")
        n_total = len(preds)
        
        if n_total == 4:
            if n_over >= self.params.vote_majority_4 or n_under >= self.params.vote_majority_4:
                vote = "over" if n_over > n_under else "under"
                confidence = "高置信度" if (n_over == 4 or n_under == 4) else "推荐"
            else:
                vote = "分歧"
                confidence = "跳过"
        elif n_total == 3:
            if n_over >= self.params.vote_majority_3 or n_under >= self.params.vote_majority_3:
                vote = "over" if n_over > n_under else "under"
                confidence = "高置信度" if (n_over == 3 or n_under == 3) else "推荐"
            else:
                vote = "分歧"
                confidence = "跳过"
        else:
            vote = "数据不足"
            confidence = ""
        
        result = {
            "match_info": f"{home_team} vs {away_team} ({date})",
            "models": {name: {"方向": d, "概率(置信度)": round(p * 100, 1) if p else None}
                       for name, d, p in preds},
            "投票结果": vote,
            "置信度": confidence,
            "投票详情": f"{n_over}/{n_total}大球",
        }
        
        if actual_goals is not None:
            result["实际进球"] = actual_goals
            result["实际赛果"] = "over" if actual_goals > 2.5 else "under"
            result["是否正确"] = result["实际赛果"] == vote if vote not in ("分歧", "数据不足") else "N/A"
        
        # 更新Elo→进球映射(用于后续比赛)
        if actual_goals is not None:
            self.m2.update_goal_mapping(match_id, actual_goals)
        
        return result
    
    def predict_all(self, ou_only: bool = True) -> List[dict]:
        """全量回测(滚动预测,无数据泄漏)"""
        results = []
        all_sorted = sorted(self.matches, key=lambda x: (x["match_date"], x["match_id"]))
        
        for m in all_sorted:
            mid = m["match_id"]
            date, ht, at = m["match_date"], m["home_team"], m["away_team"]
            actual_g = m["score_home"] + m["score_away"]
            has_ou = m.get("p_over_25") is not None
            
            if ou_only and not has_ou:
                # 仍更新Elo映射,但不记录预测结果
                self.m2.update_goal_mapping(mid, actual_g)
                continue
            
            result = self.predict_match(ht, at, date, mid, actual_g)
            result["match_id"] = mid
            result["date"] = date
            result["home"] = ht
            result["away"] = at
            result["actual_goals"] = actual_g
            results.append(result)
            
            # 更新Elo映射(已包含在predict_match中,但非ou场次需要额外更新)
            if not has_ou:
                self.m2.update_goal_mapping(mid, actual_g)
        
        return results
