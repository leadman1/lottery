"""
Dixon-Coles修正泊松模型
用于低比分相关性修正，特别适用于K联赛等平局率高的联赛
"""
import numpy as np
from scipy.stats import poisson
from typing import Tuple, Optional


def _to_python_float(val):
    """Convert numpy types to native Python types for JSON serialization"""
    if isinstance(val, (np.floating, np.integer)):
        return float(val)
    elif isinstance(val, np.ndarray):
        return val.tolist()
    return val


class DixonColesModel:
    """
    Dixon-Coles修正泊松模型
    
    核心原理：
    - 标准泊松模型假设进球独立，但实际比赛中低比分（0-0, 1-0, 0-1, 1-1）
      存在显著相关性
    - DC模型通过参数ρ修正低比分概率，使其更符合实际
    
    参数说明：
    - rho > 0: 增加低比分概率（0-0, 1-1），减少1-0/0-1概率
    - rho < 0: 减少低比分概率，增加1-0/0-1概率
    - K联赛推荐 rho = +0.05（正ρ修正，因为K联赛平局率30%全球最高）
    """
    
    def __init__(self, rho: float = -0.05):
        """
        Args:
            rho: Dixon-Coles修正系数
                 K联赛: +0.05（正ρ，增加低比分概率）
                 其他联赛: -0.05（负ρ）
        """
        self.rho = rho
    
    def _tau(self, x: int, y: int, lambda_home: float, lambda_away: float, rho: float) -> float:
        """
        Dixon-Coles τ函数 - 低比分修正因子
        
        仅对0-0, 1-0, 0-1, 1-1四个比分进行修正
        其他比分返回1.0（不修正）
        """
        if x == 0 and y == 0:
            return 1 - lambda_home * lambda_away * rho
        elif x == 0 and y == 1:
            return 1 + lambda_home * rho
        elif x == 1 and y == 0:
            return 1 + lambda_away * rho
        elif x == 1 and y == 1:
            return 1 - rho
        else:
            return 1.0
    
    def predict_score_matrix(self, lambda_home: float, lambda_away: float, 
                             max_goals: int = 7) -> np.ndarray:
        """
        预测比分概率矩阵（DC修正后）
        
        Args:
            lambda_home: 主队预期进球λ
            lambda_away: 客队预期进球λ
            max_goals: 最大进球数
            
        Returns:
            比分概率矩阵 [主队进球][客队进球]
        """
        # 限制λ在合理范围内
        lambda_home = max(0.1, min(3.5, lambda_home))
        lambda_away = max(0.1, min(3.0, lambda_away))
        
        # 创建概率矩阵
        matrix = np.zeros((max_goals + 1, max_goals + 1))
        
        for i in range(max_goals + 1):
            for j in range(max_goals + 1):
                # 标准泊松概率
                p_poisson = poisson.pmf(i, lambda_home) * poisson.pmf(j, lambda_away)
                
                # DC修正
                tau = self._tau(i, j, lambda_home, lambda_away, self.rho)
                
                matrix[i][j] = p_poisson * tau
        
        # 归一化（确保总概率为1）
        total = matrix.sum()
        if total > 0:
            matrix = matrix / total
        
        return matrix
    
    def predict_match_outcome(self, lambda_home: float, lambda_away: float) -> dict:
        """
        预测比赛结果概率（胜平负）
        
        Returns:
            {
                'home_win': 主胜概率,
                'draw': 平局概率,
                'away_win': 客胜概率,
                'expected_home_goals': 主队预期进球,
                'expected_away_goals': 客队预期进球
            }
        """
        matrix = self.predict_score_matrix(lambda_home, lambda_away)
        
        max_goals = matrix.shape[0]
        
        home_win = 0.0
        draw = 0.0
        away_win = 0.0
        
        for i in range(max_goals):
            for j in range(max_goals):
                if i > j:
                    home_win += matrix[i][j]
                elif i == j:
                    draw += matrix[i][j]
                else:
                    away_win += matrix[i][j]
        
        return {
            'home_win': _to_python_float(round(home_win, 4)),
            'draw': _to_python_float(round(draw, 4)),
            'away_win': _to_python_float(round(away_win, 4)),
            'expected_home_goals': _to_python_float(round(lambda_home, 2)),
            'expected_away_goals': _to_python_float(round(lambda_away, 2)),
        }
    
    def predict_over_under(self, lambda_home: float, lambda_away: float, 
                           line: float = 2.5) -> dict:
        """
        预测大小球概率
        
        Args:
            line: 大小球盘口（默认2.5）
            
        Returns:
            {
                'over': 大球概率,
                'under': 小球概率,
                'expected_total_goals': 预期总进球,
                'line': 盘口
            }
        """
        matrix = self.predict_score_matrix(lambda_home, lambda_away)
        
        max_goals = matrix.shape[0]
        
        over_prob = 0.0
        under_prob = 0.0
        expected_total = 0.0
        
        for i in range(max_goals):
            for j in range(max_goals):
                total = i + j
                expected_total += total * matrix[i][j]
                
                if total > line:
                    over_prob += matrix[i][j]
                else:
                    under_prob += matrix[i][j]
        
        return {
            'over': _to_python_float(round(over_prob, 4)),
            'under': _to_python_float(round(under_prob, 4)),
            'expected_total_goals': _to_python_float(round(expected_total, 2)),
            'line': line,
        }
    
    def predict_btts(self, lambda_home: float, lambda_away: float) -> dict:
        """
        预测双方进球（BTTS）概率
        
        Returns:
            {
                'btts_yes': 双方都进球概率,
                'btts_no': 至少一方不进球概率
            }
        """
        matrix = self.predict_score_matrix(lambda_home, lambda_away)
        
        max_goals = matrix.shape[0]
        
        btts_yes = 0.0
        
        for i in range(1, max_goals):
            for j in range(1, max_goals):
                btts_yes += matrix[i][j]
        
        return {
            'btts_yes': _to_python_float(round(btts_yes, 4)),
            'btts_no': _to_python_float(round(1 - btts_yes, 4)),
        }
    
    def predict_correct_score_top_n(self, lambda_home: float, lambda_away: float, 
                                     n: int = 5) -> list:
        """
        预测最可能的N个比分
        
        Returns:
            [(比分, 概率), ...]
        """
        matrix = self.predict_score_matrix(lambda_home, lambda_away)
        
        max_goals = matrix.shape[0]
        
        scores = []
        for i in range(max_goals):
            for j in range(max_goals):
                scores.append((f"{i}-{j}", _to_python_float(matrix[i][j])))
        
        # 按概率降序排序
        scores.sort(key=lambda x: x[1], reverse=True)
        
        return scores[:n]
    
    def predict_half_time(self, lambda_home: float, lambda_away: float) -> dict:
        """
        预测半场结果（假设半场进球为全场的45%）
        
        Returns:
            {
                'ht_home_win': 半场主胜概率,
                'ht_draw': 半场平局概率,
                'ht_away_win': 半场客胜概率,
                'ht_lambda_home': 半场主队预期进球,
                'ht_lambda_away': 半场客队预期进球
            }
        """
        # 半场进球约为全场的45%
        ht_lambda_home = lambda_home * 0.45
        ht_lambda_away = lambda_away * 0.45
        
        return self.predict_match_outcome(ht_lambda_home, ht_lambda_away)
    
    def predict_half_full_time(self, lambda_home: float, lambda_away: float) -> dict:
        """
        预测半全场组合概率
        
        Returns:
            {
                'HH': 主/主概率,
                'HD': 主/平概率,
                'HA': 主/客概率,
                'DH': 平/主概率,
                'DD': 平/平概率,
                'DA': 平/客概率,
                'AH': 客/主概率,
                'AD': 客/平概率,
                'AA': 客/客概率
            }
        """
        # 半场进球约为全场的45%
        ht_lambda_home = lambda_home * 0.45
        ht_lambda_away = lambda_away * 0.45
        
        # 半场比分矩阵
        ht_matrix = self.predict_score_matrix(ht_lambda_home, ht_lambda_away)
        
        # 全场比分矩阵
        ft_matrix = self.predict_score_matrix(lambda_home, lambda_away)
        
        max_goals = ht_matrix.shape[0]
        
        # 半全场组合概率
        htft = {
            'HH': 0.0, 'HD': 0.0, 'HA': 0.0,
            'DH': 0.0, 'DD': 0.0, 'DA': 0.0,
            'AH': 0.0, 'AD': 0.0, 'AA': 0.0,
        }
        
        for hi in range(max_goals):
            for hj in range(max_goals):
                # 半场结果
                if hi > hj:
                    ht_result = 'H'
                elif hi == hj:
                    ht_result = 'D'
                else:
                    ht_result = 'A'
                
                # 全场结果概率
                for fi in range(max_goals):
                    for fj in range(max_goals):
                        if fi > fj:
                            ft_result = 'H'
                        elif fi == fj:
                            ft_result = 'D'
                        else:
                            ft_result = 'A'
                        
                        key = ht_result + ft_result
                        # 假设半场和全场独立（简化计算）
                        prob = ht_matrix[hi][hj] * ft_matrix[fi][fj]
                        htft[key] += prob
        
        # 四舍五入
        for key in htft:
            htft[key] = _to_python_float(round(htft[key], 4))
        
        return htft
    
    def predict_total_goals_range(self, lambda_home: float, lambda_away: float) -> dict:
        """
        预测总进球区间概率
        
        Returns:
            {
                '0-1球': 概率,
                '2-3球': 概率,
                '4-5球': 概率,
                '6+球': 概率
            }
        """
        matrix = self.predict_score_matrix(lambda_home, lambda_away)
        
        max_goals = matrix.shape[0]
        
        ranges = {
            '0-1球': 0.0,
            '2-3球': 0.0,
            '4-5球': 0.0,
            '6+球': 0.0,
        }
        
        for i in range(max_goals):
            for j in range(max_goals):
                total = i + j
                if total <= 1:
                    ranges['0-1球'] += matrix[i][j]
                elif total <= 3:
                    ranges['2-3球'] += matrix[i][j]
                elif total <= 5:
                    ranges['4-5球'] += matrix[i][j]
                else:
                    ranges['6+球'] += matrix[i][j]
        
        # 四舍五入
        for key in ranges:
            ranges[key] = _to_python_float(round(ranges[key], 4))
        
        return ranges


# 便捷函数
def create_dc_model(rho: float = -0.05) -> DixonColesModel:
    """创建DC模型实例"""
    return DixonColesModel(rho=rho)


def predict_match(lambda_home: float, lambda_away: float, rho: float = -0.05) -> dict:
    """
    快速预测比赛结果
    
    Returns:
        完整预测结果字典
    """
    model = DixonColesModel(rho=rho)
    
    outcome = model.predict_match_outcome(lambda_home, lambda_away)
    over_under = model.predict_over_under(lambda_home, lambda_away)
    btts = model.predict_btts(lambda_home, lambda_away)
    top_scores = model.predict_correct_score_top_n(lambda_home, lambda_away, 5)
    ht_outcome = model.predict_half_time(lambda_home, lambda_away)
    htft = model.predict_half_full_time(lambda_home, lambda_away)
    total_ranges = model.predict_total_goals_range(lambda_home, lambda_away)
    
    return {
        'outcome': outcome,
        'over_under': over_under,
        'btts': btts,
        'top_scores': top_scores,
        'half_time': ht_outcome,
        'half_full_time': htft,
        'total_goals_range': total_ranges,
    }
