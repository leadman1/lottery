"""
高赔双选发现系统 API路由
"""

from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.value_double import get_value_double_service, ValueDoubleService

router = APIRouter(prefix="/value-doubles", tags=["高赔双选"])


def get_service() -> ValueDoubleService:
    return get_value_double_service()


@router.get("/today")
def get_today_value_doubles(
    db: Session = Depends(get_db),
    service: ValueDoubleService = Depends(get_service)
):
    """
    获取今日高赔双选发现报告
    """
    return service.get_today_report(db)


@router.get("/candidates")
def get_double_candidates(
    date_str: Optional[str] = Query(None, description="日期，格式YYYY-MM-DD，默认今天"),
    db: Session = Depends(get_db),
    service: ValueDoubleService = Depends(get_service)
):
    """
    获取双选候选列表（详细计算过程）
    包含每场比赛的所有双选组合及其EV计算
    """
    if not date_str:
        date_str = date.today().isoformat()
    return service.get_candidates_detail(db, date_str)


@router.get("/backtest")
def backtest_value_doubles(
    start_date: str = Query(..., description="开始日期 YYYY-MM-DD"),
    end_date: str = Query(..., description="结束日期 YYYY-MM-DD"),
    min_odds: float = Query(1.8, description="最小赔率门槛"),
    min_ev: float = Query(0.0, description="最小EV门槛"),
    db: Session = Depends(get_db),
    service: ValueDoubleService = Depends(get_service)
):
    """
    回测分析
    分析指定日期范围内高赔双选的表现
    """
    return service.backtest(db, start_date, end_date, min_odds, min_ev)


@router.get("/backtest/by-league")
def backtest_by_league(
    start_date: str = Query(..., description="开始日期 YYYY-MM-DD"),
    end_date: str = Query(..., description="结束日期 YYYY-MM-DD"),
    min_odds: float = Query(1.8, description="最小赔率门槛"),
    min_ev: float = Query(0.0, description="最小EV门槛"),
    db: Session = Depends(get_db),
    service: ValueDoubleService = Depends(get_service)
):
    """
    按联赛回测分析
    分析不同联赛高赔双选的表现差异
    """
    return service.backtest_by_league(db, start_date, end_date, min_odds, min_ev)


@router.get("/optimal-threshold")
def find_optimal_threshold(
    start_date: str = Query(..., description="开始日期 YYYY-MM-DD"),
    end_date: str = Query(..., description="结束日期 YYYY-MM-DD"),
    db: Session = Depends(get_db),
    service: ValueDoubleService = Depends(get_service)
):
    """
    寻找最优门槛
    测试不同赔率/EV门槛组合，找出ROI最高的参数
    """
    return service.find_optimal_threshold(db, start_date, end_date)


@router.get("/stats-summary")
def get_stats_summary(
    db: Session = Depends(get_db),
    service: ValueDoubleService = Depends(get_service)
):
    """
    获取统计摘要（近30天）
    """
    end_date = date.today().isoformat()
    start_date = (date.today() - timedelta(days=30)).isoformat()
    
    result = service.backtest(db, start_date, end_date, min_odds=1.8, min_ev=0.0)
    
    return {
        "period": f"{start_date} ~ {end_date}",
        "summary": {
            "total_bets": result["total_matches"],
            "hit_rate": result["hit_rate"],
            "avg_odds": result["avg_odds"],
            "avg_ev": result["avg_ev"],
            "roi": result["roi"],
            "total_profit": result["total_profit"],
        },
        "by_odds_range": result["by_odds_range"]
    }
