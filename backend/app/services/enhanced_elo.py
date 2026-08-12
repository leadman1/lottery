# -*- coding: utf-8 -*-
"""
增强型Elo计算器
================
支持赛季回归、升降级处理、联赛隔离等高级功能
"""

from dataclasses import dataclass
from typing import Tuple, Optional


@dataclass
class EloConfig:
    """Elo配置参数"""
    INITIAL_ELO: float = 1500.0      # 初始值
    K_FACTOR: float = 32.0            # 学习率
    HOME_ADVANTAGE: float = 50.0       # 主场优势
    MIN_ELO: float = 1000.0           # 下限
    MAX_ELO: float = 2000.0           # 上限
    
    # 赛季回归配置
    REGRESSION_ANCHOR: float = 1500.0  # 回归锚点（固定1500）
    REGRESSION_FACTOR: float = 0.90   # 赛季回归系数 (0.9 = 向锚点回归10%)
    # 公式: new_elo = ANCHOR × (1 - factor) + old_elo × factor
    
    # 排名调整加成
    CHAMPION_BONUS: float = 50.0     # 冠军加成
    TOP3_BONUS: float = 30.0          # 前3加成
    TOP6_BONUS: float = 15.0          # 前6加成
    RELEGATION_PENALTY: float = -30.0 # 降级区惩罚


class EnhancedEloCalculator:
    """增强型Elo计算器"""
    
    def __init__(self, config: EloConfig = None):
        self.config = config or EloConfig()
    
    def expected_score(self, rating_a: float, rating_b: float, is_home: bool = False) -> float:
        """
        计算期望得分
        
        参数:
            rating_a: A队当前Elo
            rating_b: B队当前Elo
            is_home: A队是否主场
        
        返回:
            A队的期望得分 (0-1)
        """
        home_adj = self.config.HOME_ADVANTAGE if is_home else 0
        # 正确公式：主场优势从对手Elo中减去，这样主场队期望更高
        # 确保期望之和为1，保持Elo零和守恒
        return 1.0 / (1.0 + 10 ** ((rating_b - rating_a - home_adj) / 400))
    
    def calculate_result(self, home_score: int, away_score: int) -> Tuple[float, float]:
        """
        计算实际得分
        
        返回:
            (主队得分, 客队得分)
        """
        if home_score > away_score:
            return 1.0, 0.0
        elif home_score < away_score:
            return 0.0, 1.0
        return 0.5, 0.5
    
    def calculate_elo_change(
        self,
        home_elo: float,
        away_elo: float,
        home_score: int,
        away_score: int
    ) -> Tuple[float, float]:
        """
        计算单场比赛Elo变化
        
        返回:
            (主队Elo变化, 客队Elo变化)
            注意：两队变化量之和为0，保持Elo零和守恒
        """
        # 只计算主队期望，客队期望 = 1 - 主队期望
        # 这样确保期望之和为1，保持Elo零和守恒
        home_expected = self.expected_score(home_elo, away_elo, is_home=True)
        away_expected = 1.0 - home_expected
        
        home_result, away_result = self.calculate_result(home_score, away_score)
        
        home_change = self.config.K_FACTOR * (home_result - home_expected)
        away_change = self.config.K_FACTOR * (away_result - away_expected)
        
        return home_change, away_change
    
    def update_elo(self, current_elo: float, elo_change: float) -> float:
        """
        更新Elo，确保在范围内
        """
        new_elo = current_elo + elo_change
        return max(self.config.MIN_ELO, min(self.config.MAX_ELO, new_elo))
    
    def apply_season_regression(
        self, 
        elo: float, 
        regression_factor: float = None
    ) -> float:
        """
        赛季回归：新Elo向固定锚点1500靠拢
        
        公式: new_elo = ANCHOR × (1 - factor) + old_elo × factor
        = 1500 × (1 - factor) + elo × factor
        
        参数:
            elo: 上赛季末Elo
            regression_factor: 回归系数（默认0.9，即向1500回归10%）
        
        返回:
            新赛季初始Elo
        """
        if regression_factor is None:
            regression_factor = self.config.REGRESSION_FACTOR
        
        # 向固定锚点1500回归，而非向漂移的联赛平均回归
        anchor = self.config.REGRESSION_ANCHOR
        new_elo = anchor * (1 - regression_factor) + elo * regression_factor
        
        return max(self.config.MIN_ELO, min(self.config.MAX_ELO, new_elo))
    
    def apply_ranking_adjustment(self, elo: float, position: int, total_teams: int) -> float:
        """
        根据赛季末排名调整Elo
        
        参数:
            elo: 当前Elo
            position: 排名 (1=冠军)
            total_teams: 联赛总球队数
        
        返回:
            调整后的Elo
        """
        # 计算前几名比例
        top_ratio = position / total_teams
        
        if position == 1:
            # 冠军
            adjustment = self.config.CHAMPION_BONUS
        elif position <= 3:
            # 前3
            adjustment = self.config.TOP3_BONUS
        elif position <= 6:
            # 前6（附加赛区）
            adjustment = self.config.TOP6_BONUS
        elif top_ratio >= 0.8:
            # 降级区
            adjustment = self.config.RELEGATION_PENALTY
        else:
            adjustment = 0
        
        new_elo = elo + adjustment
        return max(self.config.MIN_ELO, min(self.config.MAX_ELO, new_elo))
    
    def calculate_season_initial_elo(
        self,
        last_season_elo: float,
        position: int = None,
        total_teams: int = None,
        use_regression: bool = True,
        use_ranking: bool = False
    ) -> float:
        """
        计算新赛季初始Elo（综合多种策略）
        
        参数:
            last_season_elo: 上赛季末Elo
            position: 上赛季排名（可选）
            total_teams: 联赛总球队数（可选）
            use_regression: 是否使用回归
            use_ranking: 是否使用排名调整
        
        返回:
            新赛季初始Elo
        """
        elo = last_season_elo
        
        # 1. 应用赛季回归（向固定锚点1500回归）
        if use_regression:
            elo = self.apply_season_regression(elo)
        
        # 2. 应用排名调整
        if use_ranking and position is not None and total_teams is not None:
            elo = self.apply_ranking_adjustment(elo, position, total_teams)
        
        return elo
    
    def get_elo_color(self, elo: float) -> str:
        """根据Elo值返回颜色标识"""
        if elo >= 1700:
            return '#f5222d'  # 红色-顶级强队
        elif elo >= 1600:
            return '#fa8c16'  # 橙色-强队
        elif elo >= 1500:
            return '#52c41a'  # 绿色-中上
        elif elo >= 1400:
            return '#1890ff'  # 蓝色-中游
        elif elo >= 1300:
            return '#722ed1'  # 紫色-中下
        else:
            return '#8c8c8c'  # 灰色-弱旅
    
    def get_elo_level(self, elo: float) -> str:
        """根据Elo值返回等级描述"""
        if elo >= 1700:
            return '顶级强队'
        elif elo >= 1600:
            return '强队'
        elif elo >= 1500:
            return '中上'
        elif elo >= 1400:
            return '中游'
        elif elo >= 1300:
            return '中下'
        else:
            return '弱旅'


# 全局实例
_default_calculator: Optional[EnhancedEloCalculator] = None


def get_elo_calculator() -> EnhancedEloCalculator:
    """获取全局Elo计算器实例"""
    global _default_calculator
    if _default_calculator is None:
        _default_calculator = EnhancedEloCalculator()
    return _default_calculator
