"""
联赛分析框架 - 每个联赛独立的冷门发现与价值投注逻辑

架构设计:
- LeagueAnalyzer: 基类，定义分析接口
- 每个联赛继承并实现自己的分析规则
- AnalyzerRegistry: 动态注册和管理各联赛分析器
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional
from dataclasses import dataclass


@dataclass
class ValueBet:
    """价值投注信号"""
    direction: str          # 投注方向: home/draw/away/over/under
    odds: float             # 赔率
    actual_prob: float       # 实际概率(基于历史统计)
    implied_prob: float      # 赔率隐含概率
    deviation: float         # 偏差 = actual - implied
    confidence: str          # 置信度: high/medium/low
    reason: str              # 发现原因
    evidence_count: int      # 验证样本数
    ev_per_unit: float       # 每单位投注的期望收益


@dataclass
class ColdSurprise:
    """冷门发现信号"""
    direction: str           # 冷门方向
    expected_winner: str     # 预期赢方
    actual_winner: str       # 实际赢方(历史统计)
    upset_rate: float        # 冷门发生率
    confidence: str           # 置信度
    reason: str              # 冷门原因
    evidence_count: int      # 验证样本数


@dataclass
class OddsTrap:
    """赔率陷阱警告"""
    direction: str           # 被过度追捧的方向
    odds: float              # 当前赔率
    implied_prob: float       # 隐含概率
    actual_rate: float        # 实际胜率(历史)
    trap_strength: float      # 陷阱强度
    warning: str              # 警告信息


class LeagueAnalyzer(ABC):
    """
    联赛分析器基类
    
    每个联赛必须实现以下方法:
    - get_name(): 返回联赛名称
    - analyze_value_bets(): 分析价值投注机会
    - detect_cold_surprises(): 发现冷门规律
    - detect_traps(): 识别赔率陷阱
    - calculate_ev(): 计算期望值
    """
    
    def __init__(self, league_code: str):
        self.league_code = league_code
    
    @abstractmethod
    def get_name(self) -> str:
        """返回联赛显示名称"""
        pass
    
    @abstractmethod
    def get_stats(self) -> Dict[str, Any]:
        """
        返回联赛统计数据
        返回格式:
        {
            'total_matches': int,
            'home_win_rate': float,
            'draw_rate': float,
            'away_win_rate': float,
            'avg_goals': float,
            'over_25_rate': float,
        }
        """
        pass
    
    @abstractmethod
    def analyze_value_bets(self) -> List[ValueBet]:
        """
        分析价值投注机会
        基于历史数据找出赔率被低估的方向
        """
        pass
    
    @abstractmethod
    def detect_cold_surprises(self) -> List[ColdSurprise]:
        """
        发现冷门规律
        分析哪些条件下冷门高发
        """
        pass
    
    @abstractmethod
    def detect_traps(self) -> List[OddsTrap]:
        """
        识别赔率陷阱
        发现哪些赔率区间被市场过度追捧
        """
        pass
    
    def calculate_ev(self, prob: float, odds: float) -> float:
        """
        计算期望值(EV)
        EV = prob * odds - (1 - prob)
        """
        return prob * odds - (1 - prob)
    
    def is_value_bet(self, actual_prob: float, odds: float, threshold: float = 0.05) -> bool:
        """
        判断是否为价值投注
        条件: actual_prob > implied_prob + threshold
        """
        implied_prob = 1 / odds if odds > 0 else 0
        return actual_prob > implied_prob + threshold


class AnalyzerRegistry:
    """
    分析器注册表
    管理所有联赛的分析器
    """
    
    _analyzers: Dict[str, LeagueAnalyzer] = {}
    
    @classmethod
    def register(cls, league_code: str, analyzer: LeagueAnalyzer):
        """注册联赛分析器"""
        cls._analyzers[league_code] = analyzer
    
    @classmethod
    def get(cls, league_code: str) -> Optional[LeagueAnalyzer]:
        """获取联赛分析器"""
        return cls._analyzers.get(league_code)
    
    @classmethod
    def get_all_codes(cls) -> List[str]:
        """获取所有已注册的联赛代码"""
        return list(cls._analyzers.keys())
    
    @classmethod
    def get_analyzer_names(cls) -> Dict[str, str]:
        """获取所有分析器名称映射"""
        return {code: analyzer.get_name() for code, analyzer in cls._analyzers.items()}
