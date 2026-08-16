"""
插件注册中心 - 所有扩展功能的统一入口
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Type, Optional, Any
from dataclasses import dataclass


@dataclass
class MatchRecord:
    """比赛记录"""
    match_id: int
    league: str
    match_date: str
    home_team: str
    away_team: str
    score_home: Optional[int] = None
    score_away: Optional[int] = None
    odds_home: Optional[float] = None
    odds_draw: Optional[float] = None
    odds_away: Optional[float] = None
    extra_data: Dict[str, Any] = None
    
    @property
    def result(self) -> str:
        """比赛结果: home/draw/away"""
        if self.score_home is None or self.score_away is None:
            return "unknown"
        if self.score_home > self.score_away:
            return "home"
        elif self.score_home < self.score_away:
            return "away"
        return "draw"
    
    @property
    def is_finished(self) -> bool:
        return self.score_home is not None and self.score_away is not None


@dataclass
class MatchSnapshot:
    """某时间点的比赛数据快照（防look-ahead）"""
    match_id: int
    league: str
    match_date: str
    home_team: str
    away_team: str
    
    # 比赛前可获取的数据
    elo_home: float = 1500.0
    elo_away: float = 1500.0
    odds_home: Optional[float] = None
    odds_draw: Optional[float] = None
    odds_away: Optional[float] = None
    
    # 近况数据
    form_home: List[dict] = None  # [{"result": "W", "score": "2-1"}, ...]
    form_away: List[dict] = None
    
    # 交锋历史
    h2h_records: List[dict] = None  # [{"date": "2024-01-01", "home": "A", "away": "B", "score": "2-1"}, ...]
    
    # 额外数据
    extra: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.form_home is None:
            self.form_home = []
        if self.form_away is None:
            self.form_away = []
        if self.h2h_records is None:
            self.h2h_records = []
        if self.extra is None:
            self.extra = {}


@dataclass
class Prediction:
    """预测结果"""
    match_id: int
    home_prob: float
    draw_prob: float
    away_prob: float
    recommended: str  # home/draw/away
    confidence: float
    odds_home: Optional[float] = None
    odds_draw: Optional[float] = None
    odds_away: Optional[float] = None
    
    # v3.0 扩展字段
    three_source_prob: Dict[str, float] = None
    arbitration: Dict[str, Any] = None
    multi_model: Dict[str, Any] = None
    
    # 价值分析
    value_direction: Optional[str] = None
    value_ev: Optional[float] = None
    
    # 冷门评分（9因子系统）
    cold_score: float = 0.0          # 冷门评分总分
    cold_threshold: float = 5.0      # 冷门触发阈值
    is_cold: bool = False            # 是否触发冷门预警
    is_strong_cold: bool = False     # 是否强冷门预警
    cold_direction: str = None       # 冷门方向
    cold_favorite: str = None        # 热门方
    cold_factors: Dict[str, Any] = None  # 各因子得分详情
    cold_reason: str = None          # 冷门原因
    
    def __post_init__(self):
        if self.three_source_prob is None:
            self.three_source_prob = {}
        if self.arbitration is None:
            self.arbitration = {}
        if self.multi_model is None:
            self.multi_model = {}
        if self.cold_factors is None:
            self.cold_factors = {}
    
    def get_prob(self, direction: str) -> float:
        return {"home": self.home_prob, "draw": self.draw_prob, "away": self.away_prob}.get(direction, 0)


@dataclass
class Trade:
    """模拟交易"""
    match_id: int
    date: str
    direction: str  # home/draw/away
    odds: float
    stake: float
    prediction: Prediction
    snapshot: MatchSnapshot
    strategy: str = ""           # 使用的策略
    strategy_reason: str = ""    # 策略决策原因
    extra: Dict[str, Any] = None  # 策略额外字段
    
    def __post_init__(self):
        if self.extra is None:
            self.extra = {}


@dataclass
class TradeResult:
    """交易结果"""
    trade: Trade
    won: bool
    profit: float  # 净利润（赢时=(赔率-1)*本金；输时=-本金）
    actual_result: str  # home/draw/away
    score_home: int = None
    score_away: int = None


class DataSourcePlugin(ABC):
    """数据源插件基类"""
    name: str = "base"
    supported_leagues: List[str] = []
    
    @abstractmethod
    def load_matches(
        self, 
        league: str, 
        start_date: str, 
        end_date: str
    ) -> List[MatchRecord]:
        """加载历史比赛"""
        pass
    
    @abstractmethod
    def load_snapshot(self, match_id: int, match_date: str) -> MatchSnapshot:
        """加载某时间点的数据快照（防look-ahead）"""
        pass
    
    def get_available_leagues(self) -> List[dict]:
        """获取可用联赛列表"""
        return [{"id": lg, "name": lg} for lg in self.supported_leagues]


class PredictorPlugin(ABC):
    """预测器插件基类"""
    name: str = "base"
    
    @abstractmethod
    def predict(self, snapshot: MatchSnapshot, params: dict) -> Prediction:
        """执行预测"""
        pass


class FilterPlugin(ABC):
    """过滤器插件基类"""
    name: str = "base"
    
    @abstractmethod
    def should_bet(self, prediction: Prediction, snapshot: MatchSnapshot, context: dict) -> tuple[bool, str]:
        """
        判断是否应该投注
        返回: (是否通过, 原因)
        """
        pass


class EvaluatorPlugin(ABC):
    """评估器插件基类"""
    name: str = "base"
    
    @abstractmethod
    def evaluate(self, trades: List[Trade], results: List[TradeResult]) -> dict:
        """评估交易结果"""
        pass


class StrategyPlugin(ABC):
    """策略插件基类"""
    name: str = "base"
    display_name: str = "基础策略"
    description: str = "基础策略"
    
    @abstractmethod
    def decide(self, prediction: Prediction, snapshot: MatchSnapshot, params: dict) -> Any:
        """策略决策：判断是否投注及投注方向"""
        pass
    
    def get_trade_extra(self, prediction: Prediction, snapshot: MatchSnapshot) -> dict:
        """获取交易额外字段"""
        return {}
    
    def get_strategy_summary(self, trades: List[Trade], results: List[TradeResult]) -> dict:
        """获取策略专属统计"""
        return {}


class PluginRegistry:
    """插件注册中心"""
    _data_sources: Dict[str, Type[DataSourcePlugin]] = {}
    _predictors: Dict[str, Type[PredictorPlugin]] = {}
    _filters: Dict[str, Type[FilterPlugin]] = {}
    _evaluators: Dict[str, Type[EvaluatorPlugin]] = {}
    _strategies: Dict[str, Type[StrategyPlugin]] = {}
    
    # 实例缓存
    _data_source_instances: Dict[str, DataSourcePlugin] = {}
    _predictor_instances: Dict[str, PredictorPlugin] = {}
    _filter_instances: Dict[str, FilterPlugin] = {}
    _evaluator_instances: Dict[str, EvaluatorPlugin] = {}
    _strategy_instances: Dict[str, StrategyPlugin] = {}
    
    @classmethod
    def register_data_source(cls, name: str, plugin_class: Type[DataSourcePlugin]):
        """注册数据源插件"""
        cls._data_sources[name] = plugin_class
        
    @classmethod
    def register_predictor(cls, name: str, plugin_class: Type[PredictorPlugin]):
        """注册预测器插件"""
        cls._predictors[name] = plugin_class
        
    @classmethod
    def register_filter(cls, name: str, plugin_class: Type[FilterPlugin]):
        """注册过滤器插件"""
        cls._filters[name] = plugin_class
        
    @classmethod
    def register_evaluator(cls, name: str, plugin_class: Type[EvaluatorPlugin]):
        """注册评估器插件"""
        cls._evaluators[name] = plugin_class
    
    @classmethod
    def register_strategy(cls, name: str, plugin_class: Type[StrategyPlugin]):
        """注册策略插件"""
        cls._strategies[name] = plugin_class
    
    @classmethod
    def get_data_source(cls, name: str) -> DataSourcePlugin:
        """获取数据源实例"""
        if name not in cls._data_source_instances:
            if name in cls._data_sources:
                cls._data_source_instances[name] = cls._data_sources[name]()
            else:
                raise ValueError(f"Unknown data source: {name}")
        return cls._data_source_instances[name]
    
    @classmethod
    def get_predictor(cls, name: str) -> PredictorPlugin:
        """获取预测器实例"""
        if name not in cls._predictor_instances:
            if name in cls._predictors:
                cls._predictor_instances[name] = cls._predictors[name]()
            else:
                raise ValueError(f"Unknown predictor: {name}")
        return cls._predictor_instances[name]
    
    @classmethod
    def get_filter(cls, name: str) -> FilterPlugin:
        """获取过滤器实例"""
        if name not in cls._filter_instances:
            if name in cls._filters:
                cls._filter_instances[name] = cls._filters[name]()
            else:
                raise ValueError(f"Unknown filter: {name}")
        return cls._filter_instances[name]
    
    @classmethod
    def get_evaluator(cls, name: str) -> EvaluatorPlugin:
        """获取评估器实例"""
        if name not in cls._evaluator_instances:
            if name in cls._evaluators:
                cls._evaluator_instances[name] = cls._evaluators[name]()
            else:
                raise ValueError(f"Unknown evaluator: {name}")
        return cls._evaluator_instances[name]
    
    @classmethod
    def get_strategy(cls, name: str) -> StrategyPlugin:
        """获取策略实例"""
        if name not in cls._strategy_instances:
            if name in cls._strategies:
                cls._strategy_instances[name] = cls._strategies[name]()
            else:
                raise ValueError(f"Unknown strategy: {name}")
        return cls._strategy_instances[name]
    
    @classmethod
    def list_data_sources(cls) -> List[str]:
        return list(cls._data_sources.keys())
    
    @classmethod
    def list_predictors(cls) -> List[str]:
        return list(cls._predictors.keys())
    
    @classmethod
    def list_filters(cls) -> List[str]:
        return list(cls._filters.keys())
    
    @classmethod
    def list_evaluators(cls) -> List[str]:
        return list(cls._evaluators.keys())
    
    @classmethod
    def list_strategies(cls) -> List[str]:
        return list(cls._strategies.keys())
    
    @classmethod
    def get_strategy_info(cls) -> List[dict]:
        """获取所有策略的信息（名称、描述）"""
        infos = []
        for name in cls._strategies:
            instance = cls.get_strategy(name)
            infos.append({
                "name": name,
                "display_name": instance.display_name,
                "description": instance.description,
            })
        return infos
