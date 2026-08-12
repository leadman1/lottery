# -*- coding: utf-8 -*-
"""
联赛开发标准框架
包含通用的轮次提取、Elo计算、积分榜计算等标准函数
"""

import re
from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass


@dataclass
class RoundConfig:
    """轮次配置"""
    regular_max: int = 99          # 常规赛最大编号
    champion_start: int = 100      # 冠军组起始编号
    relegation_start: int = 200    # 保级组起始编号
    promotion_start: int = 300    # 升降级附加赛起始编号
    champion_playoff_start: int = 400  # 冠军附加赛起始编号
    cup_final_start: int = 500    # 杯赛决赛起始编号


# 默认配置
DEFAULT_ROUND_CONFIG = RoundConfig()


def extract_round_number(
    round_name: str,
    config: RoundConfig = DEFAULT_ROUND_CONFIG
) -> Optional[int]:
    """
    标准的轮次编号提取函数
    
    参数:
        round_name: 轮次名称，如 "第1轮", "冠军组第1轮"
        config: 轮次配置
    
    返回:
        标准轮次编号，失败返回 None
    
    示例:
        extract_round_number("第1轮") -> 1
        extract_round_number("冠军组第1轮") -> 101
        extract_round_number("保级组第3轮") -> 203
        extract_round_number("升降级附加赛第1回合") -> 301
    """
    if not round_name:
        return None
    
    # ========== 常规赛匹配 ==========
    # 匹配: "第1轮", "第2轮", "第33轮"
    regular_match = re.match(r'^第(\d+)轮$', round_name)
    if regular_match:
        return int(regular_match.group(1))
    
    # ========== 季后赛匹配 ==========
    # 匹配: "冠军组第1轮", "争冠组第1轮"
    champion_match = re.match(r'^(.组)第(\d+)轮$', round_name)
    if champion_match:
        prefix = champion_match.group(1)
        num = int(champion_match.group(2))
        if '冠军' in prefix or '争冠' in prefix:
            return config.champion_start + num
    
    # 匹配: "保级组第1轮", "降级组第1轮"
    relegation_match = re.match(r'^(.组)第(\d+)轮$', round_name)
    if relegation_match:
        prefix = relegation_match.group(1)
        num = int(relegation_match.group(2))
        if '保级' in prefix or '降级' in prefix:
            return config.relegation_start + num
    
    # 匹配: "升降级附加赛第1回合", "保级附加赛第1回合"
    promotion_match = re.match(r'^(.+)附加赛第(\d+)回合$', round_name)
    if promotion_match:
        num = int(promotion_match.group(2))
        return config.promotion_start + num
    
    # 匹配: "冠军附加赛第1轮"
    champion_playoff_match = re.match(r'^(.+)附加赛第(\d+)轮$', round_name)
    if champion_playoff_match:
        if '冠军' in round_name or '争冠' in round_name:
            num = int(champion_playoff_match.group(2))
            return config.champion_playoff_start + num
    
    # 匹配: "杯赛决赛1", "冠军决赛2"
    cup_final_match = re.match(r'^(.+)决赛(\d+)$', round_name)
    if cup_final_match:
        num = int(cup_final_match.group(2))
        return config.cup_final_start + num
    
    return None


def get_round_type(round_number: int) -> str:
    """
    根据轮次编号判断轮次类型
    
    返回:
        - "regular": 常规赛
        - "champion": 冠军组
        - "relegation": 保级组
        - "promotion": 升降级附加赛
        - "champion_playoff": 冠军附加赛
        - "cup_final": 杯赛决赛
        - "unknown": 未知
    """
    if 1 <= round_number <= 99:
        return "regular"
    elif 100 <= round_number <= 199:
        return "champion"
    elif 200 <= round_number <= 299:
        return "relegation"
    elif 300 <= round_number <= 399:
        return "promotion"
    elif 400 <= round_number <= 499:
        return "champion_playoff"
    elif 500 <= round_number <= 599:
        return "cup_final"
    return "unknown"


def get_round_display_name(
    round_number: int,
    round_name: str = None
) -> str:
    """
    获取轮次显示名称
    
    参数:
        round_number: 轮次编号
        round_name: 原始轮次名称（如果有）
    
    返回:
        友好的显示名称
    """
    if round_name:
        return round_name
    
    round_type = get_round_type(round_number)
    num = 0
    
    if round_type == "regular":
        return f"第{round_number}轮"
    elif round_type == "champion":
        num = round_number - 100
        return f"冠军组第{num}轮"
    elif round_type == "relegation":
        num = round_number - 200
        return f"保级组第{num}轮"
    elif round_type == "promotion":
        num = round_number - 300
        return f"升降级附加赛第{num}回合"
    elif round_type == "champion_playoff":
        num = round_number - 400
        return f"冠军附加赛第{num}轮"
    elif round_type == "cup_final":
        num = round_number - 500
        return f"杯赛决赛{num}"
    
    return f"第{round_number}轮"


def group_rounds(rounds: List[Dict]) -> Dict[str, List[Dict]]:
    """
    将轮次按类型分组
    
    参数:
        rounds: 轮次列表，每项包含 round_number 和 round_name
    
    返回:
        分组后的字典
    """
    groups = {
        'regular': [],
        'champion': [],
        'relegation': [],
        'promotion': [],
        'other': []
    }
    
    for r in rounds:
        round_num = r.get('round_number', 0)
        round_type = get_round_type(round_num)
        
        if round_type == 'regular':
            groups['regular'].append(r)
        elif round_type == 'champion':
            groups['champion'].append(r)
        elif round_type == 'relegation':
            groups['relegation'].append(r)
        elif round_type == 'promotion':
            groups['promotion'].append(r)
        else:
            groups['other'].append(r)
    
    return groups


# ========== Elo 计算标准函数 ==========

class EloCalculator:
    """标准的Elo计算器"""
    
    K_FACTOR = 32
    HOME_ADVANTAGE = 50
    INITIAL_ELO = 1500.0
    MIN_ELO = 1000.0
    MAX_ELO = 2000.0
    
    def __init__(self, initial_elo: float = None, k_factor: int = None, home_advantage: int = None):
        if initial_elo is not None:
            self.INITIAL_ELO = initial_elo
        if k_factor is not None:
            self.K_FACTOR = k_factor
        if home_advantage is not None:
            self.HOME_ADVANTAGE = home_advantage
    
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
        home_adj = self.HOME_ADVANTAGE if is_home else 0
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
        计算Elo变化
        
        返回:
            (主队Elo变化, 客队Elo变化)
            注意：两队变化量之和为0，保持Elo零和守恒
        """
        # 只计算主队期望，客队期望 = 1 - 主队期望
        # 这样确保期望之和为1，保持Elo零和守恒
        home_expected = self.expected_score(home_elo, away_elo, is_home=True)
        away_expected = 1.0 - home_expected
        
        home_result, away_result = self.calculate_result(home_score, away_score)
        
        home_change = self.K_FACTOR * (home_result - home_expected)
        away_change = self.K_FACTOR * (away_result - away_expected)
        
        return home_change, away_change
    
    def update_elo(
        self,
        current_elo: float,
        elo_change: float
    ) -> float:
        """更新Elo，确保在范围内"""
        new_elo = current_elo + elo_change
        return max(self.MIN_ELO, min(self.MAX_ELO, new_elo))
    
    def get_elo_color(self, elo: float) -> str:
        """根据Elo返回颜色代码"""
        if elo >= 1600:
            return '#f5222d'  # 红色-强队
        elif elo >= 1500:
            return '#52c41a'  # 绿色-中上
        elif elo >= 1400:
            return '#faad14'  # 黄色-中游
        return '#1890ff'  # 蓝色-弱队
    
    def get_elo_description(self, elo: float) -> str:
        """根据Elo返回描述"""
        if elo >= 1600:
            return '强队'
        elif elo >= 1500:
            return '中上'
        elif elo >= 1400:
            return '中游'
        return '弱队'


# ========== 积分榜计算标准函数 ==========

class StandingsCalculator:
    """标准的积分榜计算器"""
    
    POINTS_WIN = 3
    POINTS_DRAW = 1
    POINTS_LOSS = 0
    
    def __init__(self, points_win: int = None, points_draw: int = None):
        if points_win is not None:
            self.POINTS_WIN = points_win
        if points_draw is not None:
            self.POINTS_DRAW = points_draw
    
    def init_team_stats(self) -> Dict:
        """初始化球队统计"""
        return {
            'points': 0,
            'played': 0,
            'wins': 0,
            'draws': 0,
            'losses': 0,
            'goals_for': 0,
            'goals_against': 0,
            'goal_diff': 0,
            'home_played': 0,
            'home_wins': 0,
            'home_draws': 0,
            'home_losses': 0,
            'home_goals_for': 0,
            'home_goals_against': 0,
            'away_played': 0,
            'away_wins': 0,
            'away_draws': 0,
            'away_losses': 0,
            'away_goals_for': 0,
            'away_goals_against': 0,
        }
    
    def update_stats(
        self,
        stats: Dict,
        team: str,
        is_home: bool,
        goals_for: int,
        goals_against: int
    ):
        """更新球队统计
        
        Args:
            stats: 单个球队的统计数据字典（由init_team_stats初始化）
            team: 球队名称（仅用于兼容性，实际不使用）
            is_home: 是否主场
            goals_for: 进球数
            goals_against: 失球数
        """
        s = stats
        s['played'] += 1
        s['goals_for'] += goals_for
        s['goals_against'] += goals_against
        s['goal_diff'] = s['goals_for'] - s['goals_against']
        
        if is_home:
            s['home_played'] += 1
            s['home_goals_for'] += goals_for
            s['home_goals_against'] += goals_against
        else:
            s['away_played'] += 1
            s['away_goals_for'] += goals_for
            s['away_goals_against'] += goals_against
        
        if goals_for > goals_against:
            s['wins'] += 1
            s['points'] += self.POINTS_WIN
            if is_home:
                s['home_wins'] += 1
            else:
                s['away_wins'] += 1
        elif goals_for == goals_against:
            s['draws'] += 1
            s['points'] += self.POINTS_DRAW
            if is_home:
                s['home_draws'] += 1
            else:
                s['away_draws'] += 1
        else:
            s['losses'] += 1
            if is_home:
                s['home_losses'] += 1
            else:
                s['away_losses'] += 1
    
    def sort_teams(self, stats: Dict) -> List[Tuple[str, Dict]]:
        """
        对球队排序
        
        排序规则:
        1. 积分 (points) - 越高越好
        2. 净胜球 (goal_diff) - 越高越好
        3. 进球数 (goals_for) - 越高越好
        """
        return sorted(
            stats.items(),
            key=lambda x: (x[1]['points'], x[1]['goal_diff'], x[1]['goals_for']),
            reverse=True
        )
    
    def calculate_positions(self, sorted_teams: List[Tuple[str, Dict]]) -> List[Dict]:
        """计算排名"""
        result = []
        for pos, (team_name, stats) in enumerate(sorted_teams, 1):
            record = {
                'position': pos,
                'team_name': team_name,
                **stats
            }
            result.append(record)
        return result


# ========== 数据验证标准函数 ==========

class DataValidator:
    """标准的数据验证器"""
    
    def __init__(self, db, league_code: str, season: str):
        self.db = db
        self.league_code = league_code
        self.season = season
    
    def verify_standings_rounds(self) -> Dict:
        """验证积分榜轮次完整性"""
        from sqlalchemy import text
        
        # 获取比赛轮次数
        match_rounds = self.db.execute(text("""
            SELECT COUNT(DISTINCT round_number) 
            FROM league_match 
            WHERE league_code = :code AND season = :season
        """), {'code': self.league_code, 'season': self.season}).fetchone()[0]
        
        # 获取积分榜轮次数
        stats_rounds = self.db.execute(text("""
            SELECT COUNT(DISTINCT round_number) 
            FROM team_season_stats 
            WHERE league_code = :code AND season = :season
        """), {'code': self.league_code, 'season': self.season}).fetchone()[0]
        
        return {
            'match_rounds': match_rounds,
            'stats_rounds': stats_rounds,
            'passed': match_rounds == stats_rounds,
            'message': '匹配' if match_rounds == stats_rounds else f'不匹配: 比赛{match_rounds}轮 vs 积分榜{stats_rounds}轮'
        }
    
    def verify_elo_rounds(self) -> Dict:
        """验证Elo快照完整性"""
        from sqlalchemy import text
        
        # 获取比赛轮次数
        match_rounds = self.db.execute(text("""
            SELECT COUNT(DISTINCT round_number) 
            FROM league_match 
            WHERE league_code = :code AND season = :season
        """), {'code': self.league_code, 'season': self.season}).fetchone()[0]
        
        # 获取Elo轮次数
        elo_rounds = self.db.execute(text("""
            SELECT COUNT(DISTINCT round_number) 
            FROM team_elo_round 
            WHERE league_code = :code AND season = :season
        """), {'code': self.league_code, 'season': self.season}).fetchone()[0]
        
        return {
            'match_rounds': match_rounds,
            'elo_rounds': elo_rounds,
            'passed': match_rounds == elo_rounds,
            'message': '匹配' if match_rounds == elo_rounds else f'不匹配: 比赛{match_rounds}轮 vs Elo{elo_rounds}轮'
        }
    
    def verify_initial_elo(self) -> Dict:
        """验证第1轮Elo是否为初始值"""
        from sqlalchemy import text
        
        result = self.db.execute(text("""
            SELECT COUNT(*) 
            FROM team_elo_round 
            WHERE league_code = :code AND season = :season
            AND round_number = 1 AND ABS(elo - 1500) < 0.1
        """), {'code': self.league_code, 'season': self.season}).fetchone()[0]
        
        return {
            'initial_elo_count': result,
            'passed': result > 0,
            'message': '第1轮有初始Elo' if result > 0 else '第1轮没有初始Elo（可能是跨赛季累计）'
        }
    
    def verify_all(self) -> Dict:
        """运行所有验证"""
        return {
            'league_code': self.league_code,
            'season': self.season,
            'standings': self.verify_standings_rounds(),
            'elo': self.verify_elo_rounds(),
            'initial_elo': self.verify_initial_elo(),
            'overall_passed': all([
                self.verify_standings_rounds()['passed'],
                self.verify_elo_rounds()['passed'],
            ])
        }


# ========== 导出标准常量 ==========

ELO_COLORS = {
    'strong': '#f5222d',      # >=1600 强队
    'above_avg': '#52c41a',  # 1500-1599 中上
    'average': '#faad14',    # 1400-1499 中游
    'below_avg': '#1890ff',  # <1400 弱队
}

ELO_CONFIG = {
    'K_FACTOR': 32,
    'HOME_ADVANTAGE': 50,
    'INITIAL_ELO': 1500,
    'MIN_ELO': 1000,
    'MAX_ELO': 2000,
}


# ========== 快捷函数 ==========

def quick_validate(db, league_code: str, season: str) -> Dict:
    """快速验证联赛数据"""
    validator = DataValidator(db, league_code, season)
    return validator.verify_all()


def quick_calculate_elo(
    home_elo: float,
    away_elo: float,
    home_score: int,
    away_score: int
) -> Tuple[float, float, float, float]:
    """
    快速计算Elo变化
    
    返回:
        (新主队Elo, 新客队Elo, 主队Elo变化, 客队Elo变化)
    """
    calc = EloCalculator()
    home_change, away_change = calc.calculate_elo_change(
        home_elo, away_elo, home_score, away_score
    )
    new_home_elo = calc.update_elo(home_elo, home_change)
    new_away_elo = calc.update_elo(away_elo, away_change)
    return new_home_elo, new_away_elo, home_change, away_change
