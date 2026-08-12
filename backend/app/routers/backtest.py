"""
回测系统API路由
"""
from datetime import date, datetime
from typing import Optional, List
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.services.backtest.core import BacktestCore, BacktestConfig
from app.services.backtest.core.config import FilterConfig
from app.services.backtest.plugins import (
    HistoryDataSource, V3FusionPredictor,
    ConfidenceFilter, ValueBetFilter, OddsRangeFilter,
    ColdSurpriseFilter, ColdDirectionFilter,
    HitRateEvaluator, ROIEvaluator,
    WinDrawWinStrategy, ColdSurpriseStrategy, ValueBetStrategy,
)

router = APIRouter(prefix="/backtest", tags=["回测系统"])


# ==================== 请求模型 ====================

class BacktestRequest(BaseModel):
    """回测请求"""
    league: str = "挪超"
    strategy: str = "win_draw_win"  # 回测策略: win_draw_win/cold_surprise/value_bet
    start_date: str = "2024-01-01"
    end_date: str = "2025-12-31"
    
    # 预测器选择（real_engine=真实引擎，v3_fusion=简化版）
    predictor: str = "real_engine"  # 使用与预测分析一致的逻辑
    
    # 预测参数
    weight_elo: float = 0.30
    weight_market: float = 0.45
    weight_poisson: float = 0.25
    
    # 过滤器
    confidence_threshold: float = 0.45
    enable_confidence_filter: bool = True
    min_ev: float = 0.03
    enable_value_filter: bool = False
    odds_min: float = 1.5
    odds_max: float = 5.0
    enable_odds_filter: bool = False
    
    # 冷门过滤器
    enable_cold_filter: bool = False
    min_cold_score: float = 5.0
    require_strong_cold: bool = False
    
    # 投注配置
    stake_amount: float = 100.0


class GridSearchRequest(BaseModel):
    """网格搜索请求"""
    league: str = "挪超"
    strategy: str = "win_draw_win"
    start_date: str = "2024-01-01"
    end_date: str = "2025-12-31"
    
    # 参数网格（JSON格式）
    param_grid: dict = {
        "weight_elo": [0.25, 0.30, 0.35],
        "confidence_threshold": [0.40, 0.45, 0.50],
    }
    
    stake_amount: float = 100.0


# ==================== API端点 ====================

@router.get("/leagues")
def get_available_leagues():
    """获取可用联赛列表"""
    data_source = HistoryDataSource()
    leagues = data_source.get_available_leagues()
    return {
        "leagues": leagues,
        "count": len(leagues),
    }


@router.get("/strategies")
def get_available_strategies():
    """获取可用回测策略列表"""
    from app.services.backtest.core.registry import PluginRegistry
    strategies = PluginRegistry.get_strategy_info()
    return {
        "strategies": strategies,
        "count": len(strategies),
    }


@router.post("/run")
def run_backtest(request: BacktestRequest):
    """运行回测"""
    try:
        # 构建过滤器配置
        filters = []
        
        if request.enable_confidence_filter:
            filters.append(FilterConfig(
                name="confidence_gate",
                enabled=True,
                params={"threshold": request.confidence_threshold}
            ))
        
        if request.enable_value_filter:
            filters.append(FilterConfig(
                name="value_bet",
                enabled=True,
                params={"min_ev": request.min_ev}
            ))
        
        if request.enable_odds_filter:
            filters.append(FilterConfig(
                name="odds_range",
                enabled=True,
                params={"min": request.odds_min, "max": request.odds_max}
            ))
        
        if request.enable_cold_filter:
            filters.append(FilterConfig(
                name="cold_surprise",
                enabled=True,
                params={"min_cold_score": request.min_cold_score, "require_strong_cold": request.require_strong_cold}
            ))
        
        # 构建配置
        config = BacktestConfig(
            league=request.league,
            strategy=request.strategy,
            start_date=date.fromisoformat(request.start_date),
            end_date=date.fromisoformat(request.end_date),
            data_source="history_db",
            predictor=request.predictor,  # 使用请求中指定的预测器（默认real_engine，与预测分析一致）
            filters=filters,
            evaluators=["hit_rate", "roi"],
            params={
                "weight_elo": request.weight_elo,
                "weight_market": request.weight_market,
                "weight_poisson": request.weight_poisson,
                # 策略参数
                "strategy_params": {
                    "min_cold_score": request.min_cold_score,
                    "require_strong_cold": request.require_strong_cold,
                    "min_ev": request.min_ev,
                    "min_confidence": request.confidence_threshold,
                },
            },
            stake_amount=request.stake_amount,
            verbose=False,
            save_trades=True,
        )
        
        # 运行回测
        engine = BacktestCore(config)
        result = engine.run()
        
        return result.to_dict()
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/grid-search")
def run_grid_search(request: GridSearchRequest):
    """运行网格搜索"""
    try:
        # 构建配置
        config = BacktestConfig(
            league=request.league,
            strategy=request.strategy,
            start_date=date.fromisoformat(request.start_date),
            end_date=date.fromisoformat(request.end_date),
            data_source="history_db",
            predictor="real_engine",  # 使用真实引擎，与预测分析一致
            filters=[
                FilterConfig(name="confidence_gate", enabled=True, params={"threshold": 0.45}),
            ],
            evaluators=["hit_rate", "roi"],
            stake_amount=request.stake_amount,
            verbose=False,
            save_trades=False,
        )
        
        # 运行网格搜索
        engine = BacktestCore(config)
        results = engine.run_grid_search(request.param_grid)
        
        # 汇总结果
        summary = []
        for r in results:
            roi = r.metrics.get("roi", {}).get("roi", 0)
            win_rate = r.metrics.get("hit_rate", {}).get("win_rate", 0)
            params = r.metrics.get("params", {})
            
            summary.append({
                "params": params,
                "roi": roi,
                "roi_pct": f"{roi*100:.2f}%",
                "win_rate": win_rate,
                "win_rate_pct": f"{win_rate*100:.1f}%",
                "trades": r.traded_matches,
            })
        
        # 按ROI排序
        summary.sort(key=lambda x: x["roi"], reverse=True)
        
        return {
            "total_combinations": len(summary),
            "best_params": summary[0] if summary else None,
            "results": summary[:20],  # 返回前20个
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/plugins")
def get_available_plugins():
    """获取可用插件列表"""
    from app.services.backtest.core.registry import PluginRegistry
    
    return {
        "data_sources": PluginRegistry.list_data_sources(),
        "predictors": PluginRegistry.list_predictors(),
        "filters": PluginRegistry.list_filters(),
        "evaluators": PluginRegistry.list_evaluators(),
        "strategies": PluginRegistry.list_strategies(),
    }
