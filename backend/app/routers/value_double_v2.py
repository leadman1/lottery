"""
高赔双选发现系统 V2 API路由
增强版：返回详细选择原因和所有候选比赛
"""

from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.value_double_v2 import (
    get_value_double_service_v2, 
    ValueDoubleServiceV2,
    StrategyType,
    DIRECTION_CN
)

router = APIRouter(prefix="/value-doubles-v2", tags=["高赔双选V2"])


def get_service() -> ValueDoubleServiceV2:
    return get_value_double_service_v2()


@router.get("/today")
def get_today_analysis_v2(
    db: Session = Depends(get_db),
    service: ValueDoubleServiceV2 = Depends(get_service)
):
    """
    获取今日双选分析（3种策略对比）
    """
    return service.get_today_analysis(db)


@router.get("/backtest-compare")
def backtest_compare_v2(
    start_date: str = Query(..., description="开始日期 YYYY-MM-DD"),
    end_date: str = Query(..., description="结束日期 YYYY-MM-DD"),
    min_odds: float = Query(1.8, description="最低赔率"),
    db: Session = Depends(get_db),
    service: ValueDoubleServiceV2 = Depends(get_service)
):
    """
    对比3种策略的回测效果（增强版：包含详细记录）
    """
    result = service.backtest_compare_detailed(db, start_date, end_date, min_odds)
    
    return {
        "date_range": f"{start_date} ~ {end_date}",
        "min_odds": min_odds,
        "strategy_A": {
            "name": "保守策略",
            "description": "两个方向EV都为正，赔率>1.8",
            "total_bets": result["strategy_A"]["total_bets"],
            "total_hits": result["strategy_A"]["total_hits"],
            "hit_rate": result["strategy_A"]["hit_rate"],
            "avg_odds": result["strategy_A"]["avg_odds"],
            "avg_ev": result["strategy_A"]["avg_ev"],
            "roi": result["strategy_A"]["roi"],
            "by_odds_range": result["strategy_A"]["by_odds_range"],
            "records": result["strategy_A"]["records"]
        },
        "strategy_B": {
            "name": "进取策略",
            "description": "EV最高方向 + 任意次高方向，赔率>1.8",
            "total_bets": result["strategy_B"]["total_bets"],
            "total_hits": result["strategy_B"]["total_hits"],
            "hit_rate": result["strategy_B"]["hit_rate"],
            "avg_odds": result["strategy_B"]["avg_odds"],
            "avg_ev": result["strategy_B"]["avg_ev"],
            "roi": result["strategy_B"]["roi"],
            "by_odds_range": result["strategy_B"]["by_odds_range"],
            "records": result["strategy_B"]["records"]
        },
        "strategy_C": {
            "name": "门槛策略",
            "description": "EV>5%选单选，0<EV<5%选双选",
            "total_bets": result["strategy_C"]["total_bets"],
            "total_hits": result["strategy_C"]["total_hits"],
            "hit_rate": result["strategy_C"]["hit_rate"],
            "avg_odds": result["strategy_C"]["avg_odds"],
            "avg_ev": result["strategy_C"]["avg_ev"],
            "roi": result["strategy_C"]["roi"],
            "by_odds_range": result["strategy_C"]["by_odds_range"],
            "records": result["strategy_C"]["records"]
        },
        "best_strategy": {
            "type": result["best_strategy"],
            "name": {"A": "保守策略", "B": "进取策略", "C": "门槛策略"}.get(result["best_strategy"], ""),
            "roi": result["best_roi"]
        }
    }


@router.get("/candidates-detail")
def get_candidates_detail(
    target_date: str = Query(..., description="目标日期 YYYY-MM-DD"),
    min_odds: float = Query(1.8, description="最低赔率"),
    db: Session = Depends(get_db),
    service: ValueDoubleServiceV2 = Depends(get_service)
):
    """
    获取指定日期的所有候选比赛详情（包含选择原因）
    """
    return service.get_candidates_detail(db, target_date, min_odds)
