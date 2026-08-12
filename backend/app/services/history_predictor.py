"""
历史数据预测器 (优化版)
=============
对历史数据库中的比赛进行预测，使用四源融合模型：
1. Elo概率 - 基于球队历史表现计算
2. 赔率概率 - 从历史赔率去水
3. 近况概率 - 基于近期表现
4. 历史规律 - 第四预测源

优化：预计算所有特征，避免重复计算
"""

import sqlite3
from typing import Optional, Dict, List
from collections import defaultdict

class HistoryPredictor:
    """历史数据预测器 - 回溯计算模型概率（优化版）"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        # 检测表结构
        self._detect_schema()
        # 预计算所有特征
        self._precompute()
    
    def _detect_schema(self):
        """检测表结构，确定主键字段"""
        c = self.conn.cursor()
        c.execute("PRAGMA table_info(matches)")
        cols = [row[1] for row in c.fetchall()]
        if "id" in cols:
            self.id_field = "id"
        elif "match_id" in cols:
            self.id_field = "match_id"
        else:
            self.id_field = "rowid"
    
    def _precompute(self):
        """预计算所有特征（Elo、近况等）"""
        c = self.conn.cursor()
        c.execute(f"""
            SELECT {self.id_field} as id, match_date, home_team, away_team, 
                   score_home, score_away,
                   odd_home, odd_draw, odd_away
            FROM matches 
            WHERE score_home IS NOT NULL
            ORDER BY match_date
        """)
        self.matches = [dict(row) for row in c.fetchall()]
        
        # 预计算Elo
        self._precompute_elo()
        
        # 预计算近况
        self._precompute_form()
        
        # 预计算联赛基线
        self._precompute_baseline()
    
    def _precompute_elo(self):
        """预计算每场比赛前的Elo评分"""
        elo = defaultdict(lambda: 1500.0)
        K = 32
        self.match_elo = {}  # match_id -> (elo_home, elo_away)
        
        for m in self.matches:
            ht, at = m['home_team'], m['away_team']
            he, ae = elo[ht], elo[at]
            
            # 记录比赛前的Elo
            self.match_elo[m['id']] = (he, ae)
            
            # 计算预期胜率
            dr = (he + 65) - ae
            exp_h = 1.0 / (1.0 + 10.0 ** (-dr / 400.0))
            
            # 实际结果
            sh, sa = m['score_home'], m['score_away']
            if sh > sa:
                act_h, act_a = 1.0, 0.0
            elif sh < sa:
                act_h, act_a = 0.0, 1.0
            else:
                act_h, act_a = 0.5, 0.5
            
            # 更新Elo
            elo[ht] = he + K * (act_h - exp_h)
            elo[at] = ae + K * (act_a - (1 - exp_h))
    
    def _precompute_form(self):
        """预计算每场比赛前各球队的近况"""
        self.team_form = defaultdict(list)  # team -> [(date, points), ...]
        
        for m in self.matches:
            ht, at = m['home_team'], m['away_team']
            date = m['match_date']
            
            sh, sa = m['score_home'], m['score_away']
            
            # 主队
            if sh > sa:
                self.team_form[ht].append((date, 1.0))  # 赢
            elif sh == sa:
                self.team_form[ht].append((date, 0.5))  # 平
            else:
                self.team_form[ht].append((date, 0.0))  # 输
            
            # 客队
            if sa > sh:
                self.team_form[at].append((date, 1.0))
            elif sa == sh:
                self.team_form[at].append((date, 0.5))
            else:
                self.team_form[at].append((date, 0.0))
    
    def _precompute_baseline(self):
        """预计算联赛基线（胜平负率）"""
        home_wins, draws, away_wins = 0, 0, 0
        
        for m in self.matches:
            sh, sa = m['score_home'], m['score_away']
            if sh > sa:
                home_wins += 1
            elif sh == sa:
                draws += 1
            else:
                away_wins += 1
        
        total = home_wins + draws + away_wins
        if total > 0:
            self.baseline = {
                'home': home_wins / total,
                'draw': draws / total,
                'away': away_wins / total
            }
        else:
            self.baseline = {'home': 1/3, 'draw': 1/3, 'away': 1/3}
    
    def _get_team_form(self, team: str, cutoff_date: str, n: int = 5) -> float:
        """获取球队在截止日期前的近况"""
        form = self.team_form.get(team, [])
        
        # 只取截止日期之前的
        recent = [(d, p) for d, p in form if d < cutoff_date]
        
        if not recent:
            return 0.5
        
        # 取最近n场
        recent = recent[-n:]
        
        # 加权平均（近期权重更高）
        total = 0.0
        weight = 0.0
        for i, (_, p) in enumerate(reversed(recent)):
            w = 0.5 ** i
            total += p * w
            weight += w
        
        return total / weight if weight > 0 else 0.5
    
    def close(self):
        self.conn.close()
    
    def predict_match(self, home_team: str, away_team: str, match_date: str,
                      odds_home: float = None, odds_draw: float = None, 
                      odds_away: float = None) -> Optional[Dict]:
        """
        预测单场比赛
        """
        try:
            # 1. Elo概率
            elo_h, elo_a = 1500.0, 1500.0
            for m in self.matches:
                if m['match_date'] < match_date:
                    if m['home_team'] == home_team:
                        elo_h = self.match_elo.get(m['id'], (1500.0, 1500.0))[0]
                    if m['away_team'] == away_team:
                        elo_a = self.match_elo.get(m['id'], (1500.0, 1500.0))[1]
            
            # 获取比赛前的Elo
            elo_before = 1500.0
            for m in self.matches:
                if m['match_date'] >= match_date:
                    break
                if m['home_team'] == home_team and m['away_team'] == away_team:
                    elo_before = self.match_elo.get(m['id'], (1500.0, 1500.0))[0]
                    elo_a = self.match_elo.get(m['id'], (1500.0, 1500.0))[1]
                    break
            
            dr = (elo_before + 65) - elo_a
            elo_exp_h = 1.0 / (1.0 + 10.0 ** (-dr / 400.0))
            elo_exp_a = 1.0 / (1.0 + 10.0 ** (-(-dr) / 400.0))
            elo_exp_d = 1.0 - elo_exp_h - elo_exp_a
            
            elo_prob = {
                'home': 0.7 * elo_exp_h + 0.3 * self.baseline['home'],
                'draw': 0.7 * max(elo_exp_d, self.baseline['draw']) + 0.3 * self.baseline['draw'],
                'away': 0.7 * elo_exp_a + 0.3 * self.baseline['away']
            }
            
            total = sum(elo_prob.values())
            elo_prob = {k: v/total for k, v in elo_prob.items()}
            
            # 2. 近况概率
            form_h = self._get_team_form(home_team, match_date)
            form_a = self._get_team_form(away_team, match_date)
            form_diff = form_h - form_a
            
            form_prob = {
                'home': 0.5 + form_diff * 0.3,
                'draw': 0.3,
                'away': 0.5 - form_diff * 0.3
            }
            
            # 3. 赔率概率（如果提供）
            odds_prob = None
            if odds_home and odds_draw and odds_away:
                total_odds = 1/odds_home + 1/odds_draw + 1/odds_away
                odds_prob = {
                    'home': (1/odds_home) / total_odds,
                    'draw': (1/odds_draw) / total_odds,
                    'away': (1/odds_away) / total_odds
                }
            
            # 4. 四源融合
            if odds_prob:
                final_prob = {
                    'home': 0.35 * elo_prob['home'] + 0.25 * form_prob['home'] + 
                             0.25 * odds_prob['home'] + 0.15 * self.baseline['home'],
                    'draw': 0.35 * elo_prob['draw'] + 0.25 * form_prob['draw'] + 
                             0.25 * odds_prob['draw'] + 0.15 * self.baseline['draw'],
                    'away': 0.35 * elo_prob['away'] + 0.25 * form_prob['away'] + 
                             0.25 * odds_prob['away'] + 0.15 * self.baseline['away']
                }
            else:
                final_prob = {
                    'home': 0.5 * elo_prob['home'] + 0.3 * form_prob['home'] + 0.2 * self.baseline['home'],
                    'draw': 0.5 * elo_prob['draw'] + 0.3 * form_prob['draw'] + 0.2 * self.baseline['draw'],
                    'away': 0.5 * elo_prob['away'] + 0.3 * form_prob['away'] + 0.2 * self.baseline['away']
                }
            
            total = sum(final_prob.values())
            final_prob = {k: v/total for k, v in final_prob.items()}
            
            return {
                'home_prob': final_prob['home'],
                'draw_prob': final_prob['draw'],
                'away_prob': final_prob['away'],
                'elo_prob': elo_prob,
                'form_prob': form_prob,
                'odds_prob': odds_prob,
                'baseline': self.baseline,
                'source': 'elo+form+odds' if odds_prob else 'elo+form'
            }
            
        except Exception as e:
            print(f"预测失败: {e}")
            return None


def predict_single_match(db_path: str, home_team: str, away_team: str, 
                         match_date: str, odds_home: float = None,
                         odds_draw: float = None, odds_away: float = None) -> Optional[Dict]:
    """快捷函数：预测单场比赛"""
    predictor = HistoryPredictor(db_path)
    try:
        return predictor.predict_match(home_team, away_team, match_date, 
                                       odds_home, odds_draw, odds_away)
    finally:
        predictor.close()
