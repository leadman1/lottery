"""
回测核心引擎 - 协调各插件执行
"""
import logging
from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime

from .config import BacktestConfig, FilterConfig
from .registry import (
    PluginRegistry, MatchRecord, MatchSnapshot, Prediction, 
    Trade, TradeResult, DataSourcePlugin, PredictorPlugin, FilterPlugin, EvaluatorPlugin, StrategyPlugin
)
from .strategy import StrategyDecision

logger = logging.getLogger(__name__)


@dataclass
class BacktestResult:
    """回测结果"""
    config: dict
    strategy: str = "win_draw_win"       # 使用的策略
    strategy_name: str = "胜平负回测"    # 策略显示名
    total_matches: int = 0
    traded_matches: int = 0
    won_trades: int = 0
    lost_trades: int = 0
    
    trades: List[Trade] = field(default_factory=list)
    results: List[TradeResult] = field(default_factory=list)
    
    metrics: Dict[str, Any] = field(default_factory=dict)
    strategy_summary: Dict[str, Any] = field(default_factory=dict)  # 策略专属统计
    
    started_at: str = ""
    completed_at: str = ""
    
    def to_dict(self) -> dict:
        # 构建详细交易记录
        trade_details = []
        for i, (trade, result) in enumerate(zip(self.trades, self.results)):
            snapshot = trade.snapshot
            pred = trade.prediction
            
            trade_details.append({
                "index": i + 1,
                "match_id": trade.match_id,
                "date": trade.date,
                "home_team": snapshot.home_team if snapshot else "",
                "away_team": snapshot.away_team if snapshot else "",
                "score": f"{result.score_home}-{result.score_away}" if result.score_home is not None else "",
                "actual_result": result.actual_result,
                # 策略信息
                "strategy": trade.strategy,
                "strategy_reason": trade.strategy_reason,
                # 预测信息
                "direction": trade.direction,
                "odds": trade.odds,
                "stake": trade.stake,
                # 概率预测
                "prob_home": round(pred.home_prob * 100, 1) if pred else 0,
                "prob_draw": round(pred.draw_prob * 100, 1) if pred else 0,
                "prob_away": round(pred.away_prob * 100, 1) if pred else 0,
                "recommended": pred.recommended if pred else "",
                "confidence": round(pred.confidence * 100, 1) if pred else 0,
                # 价值分析
                "value_direction": pred.value_direction if pred else None,
                "value_ev": round(pred.value_ev * 100, 1) if pred and pred.value_ev else None,
                # 冷门评分（9因子系统）
                "cold_score": round(pred.cold_score, 1) if pred and pred.cold_score else 0,
                "cold_threshold": pred.cold_threshold if pred else 5.0,
                "is_cold": pred.is_cold if pred else False,
                "is_strong_cold": pred.is_strong_cold if pred else False,
                "cold_direction": pred.cold_direction if pred else None,
                "cold_reason": pred.cold_reason if pred else None,
                # 冷门因子详情
                "cold_factors": self._format_cold_factors(pred.cold_factors) if pred and pred.cold_factors else {},
                # 赔率概率
                "odds_home": snapshot.odds_home if snapshot else None,
                "odds_draw": snapshot.odds_draw if snapshot else None,
                "odds_away": snapshot.odds_away if snapshot else None,
                # 真实赔率隐含概率
                "implied_home": round(1/snapshot.odds_home * 100, 1) if snapshot and snapshot.odds_home else None,
                "implied_draw": round(1/snapshot.odds_draw * 100, 1) if snapshot and snapshot.odds_draw else None,
                "implied_away": round(1/snapshot.odds_away * 100, 1) if snapshot and snapshot.odds_away else None,
                # 偏差分析
                "deviation_home": round((pred.home_prob - 1/snapshot.odds_home) * 100, 1) if pred and snapshot and snapshot.odds_home else None,
                "deviation_draw": round((pred.draw_prob - 1/snapshot.odds_draw) * 100, 1) if pred and snapshot and snapshot.odds_draw else None,
                "deviation_away": round((pred.away_prob - 1/snapshot.odds_away) * 100, 1) if pred and snapshot and snapshot.odds_away else None,
                # 结果
                "won": result.won,
                "profit": result.profit,
            })
        
        # 统计冷门相关
        cold_trades = [t for t in trade_details if t.get("is_cold")]
        strong_cold_trades = [t for t in trade_details if t.get("is_strong_cold")]
        
        cold_won = sum(1 for t in cold_trades if t.get("won"))
        strong_cold_won = sum(1 for t in strong_cold_trades if t.get("won"))
        
        return {
            "config": self.config,
            "strategy": self.strategy,
            "strategy_name": self.strategy_name,
            "summary": {
                "total_matches": self.total_matches,
                "traded_matches": self.traded_matches,
                "won_trades": self.won_trades,
                "lost_trades": self.lost_trades,
                "win_rate": self.won_trades / self.traded_matches if self.traded_matches > 0 else 0,
                # 冷门统计
                "cold_count": len(cold_trades),
                "cold_won": cold_won,
                "cold_win_rate": cold_won / len(cold_trades) if cold_trades else 0,
                "strong_cold_count": len(strong_cold_trades),
                "strong_cold_won": strong_cold_won,
                "strong_cold_win_rate": strong_cold_won / len(strong_cold_trades) if strong_cold_trades else 0,
            },
            "metrics": self.metrics,
            "strategy_summary": self.strategy_summary,
            "trades": trade_details,  # 完整交易详情
            "started_at": self.started_at,
            "completed_at": self.completed_at,
        }
    
    @staticmethod
    def _format_cold_factors(factors: dict) -> dict:
        """格式化冷门因子详情用于展示"""
        if not factors:
            return {}
        result = {}
        for key, val in factors.items():
            if isinstance(val, dict):
                score = val.get("score", 0)
                max_score = val.get("max", "?")
                desc = val.get("desc", key)
                result[key] = f"{desc}: {score}/{max_score}"
            else:
                result[key] = val
        return result


class HookManager:
    """Hook管理系统"""
    
    def __init__(self):
        self._hooks: Dict[str, List[Callable]] = {}
    
    def register(self, event: str, callback: Callable):
        """注册Hook"""
        if event not in self._hooks:
            self._hooks[event] = []
        self._hooks[event].append(callback)
    
    def trigger(self, event: str, *args, **kwargs):
        """触发Hook"""
        for callback in self._hooks.get(event, []):
            try:
                callback(*args, **kwargs)
            except Exception as e:
                logger.warning(f"Hook {event} failed: {e}")


class BacktestCore:
    """
    回测核心调度器
    协调各插件执行，支持Hook扩展
    """
    
    def __init__(self, config: BacktestConfig):
        self.config = config
        self.hooks = HookManager()
        self._data_source: Optional[DataSourcePlugin] = None
        self._predictor: Optional[PredictorPlugin] = None
        self._strategy: Optional[StrategyPlugin] = None
        self._filters: List[tuple[FilterPlugin, FilterConfig]] = []
        self._evaluators: Dict[str, EvaluatorPlugin] = {}
        
    def _init_plugins(self):
        """初始化插件"""
        # 数据源
        self._data_source = PluginRegistry.get_data_source(self.config.data_source)
        
        # 预测器
        self._predictor = PluginRegistry.get_predictor(self.config.predictor)
        
        # 策略
        self._strategy = PluginRegistry.get_strategy(self.config.strategy)
        
        # 过滤器
        self._filters = []
        for filter_config in self.config.filters:
            if filter_config.enabled:
                try:
                    filter_plugin = PluginRegistry.get_filter(filter_config.name)
                    self._filters.append((filter_plugin, filter_config))
                except ValueError as e:
                    logger.warning(f"Filter {filter_config.name} not found: {e}")
        
        # 评估器
        self._evaluators = {}
        for eval_name in self.config.evaluators:
            try:
                self._evaluators[eval_name] = PluginRegistry.get_evaluator(eval_name)
            except ValueError as e:
                logger.warning(f"Evaluator {eval_name} not found: {e}")
    
    def run(self) -> BacktestResult:
        """
        执行回测
        """
        result = BacktestResult(
            config=self.config.to_dict(),
            started_at=datetime.now().isoformat(),
        )
        
        # 初始化插件
        self._init_plugins()
        
        # 设置策略信息
        result.strategy = self.config.strategy
        result.strategy_name = self._strategy.display_name
        
        # 触发开始Hook
        self.hooks.trigger("backtest_start", self.config)
        
        # 加载比赛数据
        matches = self._data_source.load_matches(
            league=self.config.league,
            start_date=self.config.start_date.isoformat(),
            end_date=self.config.end_date.isoformat(),
        )
        
        result.total_matches = len(matches)
        logger.info(f"Loaded {len(matches)} matches for {self.config.league}")
        
        # 主循环
        for match in matches:
            self._process_match(match, result)
        
        # 计算评估指标
        if result.results:
            result.won_trades = sum(1 for r in result.results if r.won)
            result.lost_trades = sum(1 for r in result.results if not r.won)
        
        for eval_name, evaluator in self._evaluators.items():
            try:
                eval_result = evaluator.evaluate(result.trades, result.results)
                result.metrics[eval_name] = eval_result
            except Exception as e:
                logger.error(f"Evaluator {eval_name} failed: {e}")
        
        # 计算策略专属统计
        try:
            result.strategy_summary = self._strategy.get_strategy_summary(result.trades, result.results)
        except Exception as e:
            logger.warning(f"Strategy summary failed: {e}")
        
        result.completed_at = datetime.now().isoformat()
        
        # 触发结束Hook
        self.hooks.trigger("backtest_end", result)
        
        return result
    
    def _process_match(self, match: MatchRecord, result: BacktestResult):
        """处理单场比赛"""
        # 触发Hook
        self.hooks.trigger("match_start", match)
        
        # 只处理有赛果的比赛
        if not match.is_finished:
            return
        
        # 加载比赛快照（防look-ahead）
        try:
            snapshot = self._data_source.load_snapshot(
                match_id=match.match_id,
                match_date=match.match_date,
                league=match.league,  # 传入联赛以避免跨库ID冲突
            )
        except Exception as e:
            logger.debug(f"Failed to load snapshot for match {match.match_id}: {e}")
            return
        
        # 执行预测
        try:
            prediction = self._predictor.predict(snapshot, self.config.params)
        except Exception as e:
            logger.debug(f"Prediction failed for match {match.match_id}: {e}")
            return
        
        # 过滤器链
        context = {"match": match, "snapshot": snapshot}
        passed_filters = []
        
        for filter_plugin, filter_config in self._filters:
            try:
                should_bet, reason = filter_plugin.should_bet(
                    prediction, snapshot, {**context, **filter_config.params}
                )
                if not should_bet:
                    self.hooks.trigger("filter_rejected", match, filter_plugin.name, reason)
                    return
                passed_filters.append((filter_plugin.name, reason))
            except Exception as e:
                logger.warning(f"Filter {filter_plugin.name} failed: {e}")
                return
        
        # 策略决策：决定是否投注及投注方向
        try:
            strategy_params = self.config.params.get("strategy_params", {})
            decision = self._strategy.decide(prediction, snapshot, strategy_params)
        except Exception as e:
            logger.warning(f"Strategy {self._strategy.name} decision failed: {e}")
            return
        
        if not decision.should_bet:
            self.hooks.trigger("filter_rejected", match, self._strategy.name, decision.reason or "策略不投注")
            return
        
        # 创建交易
        direction = decision.direction or prediction.recommended
        
        # 使用真实赔率
        odds = None
        if direction == "home" and match.odds_home:
            odds = match.odds_home
        elif direction == "draw" and match.odds_draw:
            odds = match.odds_draw
        elif direction == "away" and match.odds_away:
            odds = match.odds_away
        
        if odds is None:
            # 回退到模型概率
            odds = prediction.get_prob(direction)
        
        trade = Trade(
            match_id=match.match_id,
            date=match.match_date,
            direction=direction,
            odds=odds,
            stake=self.config.stake_amount,
            prediction=prediction,
            snapshot=snapshot,
            strategy=self._strategy.name,
            strategy_reason=decision.reason or "",
            extra=decision.extra or {},
        )
        
        # 计算结果
        actual_result = match.result
        won = (direction == actual_result)
        # 赢时利润为净利润：(赔率-1) × 本金；输时损失全部本金。
        # 注意：不能用 odds * stake（那会把本金也算作利润，导致 ROI/期望值被放大一倍）。
        profit = (odds - 1) * self.config.stake_amount if won else -self.config.stake_amount
        
        trade_result = TradeResult(
            trade=trade,
            won=won,
            profit=profit,
            actual_result=actual_result,
            score_home=match.score_home,
            score_away=match.score_away,
        )
        
        result.trades.append(trade)
        result.results.append(trade_result)
        result.traded_matches += 1
        
        # 触发Hook
        self.hooks.trigger("trade_recorded", trade, trade_result)
        self.hooks.trigger("match_end", match, prediction, trade_result)
    
    def run_grid_search(self, param_grid: Dict[str, List[Any]]) -> List[BacktestResult]:
        """
        执行网格搜索
        param_grid: {"param_name": [value1, value2, ...]}
        """
        from itertools import product
        
        results = []
        param_names = list(param_grid.keys())
        param_values = list(param_grid.values())
        
        for values in product(*param_values):
            params = dict(zip(param_names, values))
            config = BacktestConfig(
                league=self.config.league,
                strategy=self.config.strategy,
                start_date=self.config.start_date,
                end_date=self.config.end_date,
                data_source=self.config.data_source,
                predictor=self.config.predictor,
                filters=self.config.filters,
                evaluators=self.config.evaluators,
                params={**self.config.params, **params},
                stake_type=self.config.stake_type,
                stake_amount=self.config.stake_amount,
            )
            
            engine = BacktestCore(config)
            # 复制hooks
            engine.hooks = self.hooks
            
            result = engine.run()
            result.metrics["params"] = params
            results.append(result)
            
            logger.info(f"Grid search: {params} -> ROI: {result.metrics.get('roi', {}).get('roi', 0):.2%}")
        
        return results
