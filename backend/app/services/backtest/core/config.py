"""
回测配置 - 配置驱动设计
"""
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from datetime import date


@dataclass
class FilterConfig:
    """过滤器配置"""
    name: str
    enabled: bool = True
    params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BacktestConfig:
    """回测配置"""
    # 基本配置
    league: str = "挪超"
    start_date: date = field(default_factory=lambda: date(2024, 1, 1))
    end_date: date = field(default_factory=lambda: date.today)
    
    # 策略配置（win_draw_win/cold_surprise/value_bet）
    strategy: str = "win_draw_win"
    
    # 插件配置
    data_source: str = "history_db"
    predictor: str = "v3_fusion"
    filters: List[FilterConfig] = field(default_factory=list)
    evaluators: List[str] = field(default_factory=lambda: ["hit_rate", "roi"])
    
    # 预测参数（可覆盖联赛默认参数）
    params: Dict[str, Any] = field(default_factory=dict)
    
    # 投注配置
    stake_type: str = "flat"  # flat=均注, proportional=比例注
    stake_amount: float = 100.0  # 投注金额
    
    # 调试选项
    verbose: bool = False
    save_trades: bool = True
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "league": self.league,
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat(),
            "strategy": self.strategy,
            "data_source": self.data_source,
            "predictor": self.predictor,
            "filters": [
                {"name": f.name, "enabled": f.enabled, "params": f.params}
                for f in self.filters
            ],
            "evaluators": self.evaluators,
            "params": self.params,
            "stake_type": self.stake_type,
            "stake_amount": self.stake_amount,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "BacktestConfig":
        """从字典创建"""
        config = cls(
            league=data.get("league", "挪超"),
            start_date=date.fromisoformat(data["start_date"]) if "start_date" in data else cls.start_date,
            end_date=date.fromisoformat(data["end_date"]) if "end_date" in data else cls.end_date,
            strategy=data.get("strategy", "win_draw_win"),
            data_source=data.get("data_source", "history_db"),
            predictor=data.get("predictor", "v3_fusion"),
            params=data.get("params", {}),
            stake_type=data.get("stake_type", "flat"),
            stake_amount=data.get("stake_amount", 100.0),
            verbose=data.get("verbose", False),
            save_trades=data.get("save_trades", True),
        )
        
        # 解析过滤器
        if "filters" in data:
            config.filters = [
                FilterConfig(name=f["name"], enabled=f.get("enabled", True), params=f.get("params", {}))
                for f in data["filters"]
            ]
        
        # 解析评估器
        if "evaluators" in data:
            config.evaluators = data["evaluators"]
        
        return config


@dataclass
class ParamGrid:
    """参数网格定义（用于网格搜索）"""
    param_name: str
    values: List[Any]
    
    def __iter__(self):
        return iter(self.values)
    
    @property
    def count(self) -> int:
        return len(self.values)
