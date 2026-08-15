# -*- coding: utf-8 -*-
"""
双选2串1路由
基于高赔双选的自动2串1投注
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.services.double_parlay import get_double_parlay_service, DoubleParlayService

router = APIRouter(prefix="/double-parlay", tags=["双选2串1"])


def get_service() -> DoubleParlayService:
    return get_double_parlay_service()


@router.get("/matches")
def get_matches(
    db: Session = Depends(get_db),
    service: DoubleParlayService = Depends(get_service)
):
    """
    获取今天期次的所有比赛（标记推荐状态）
    """
    return service.get_matches_with_recommendation(db)


@router.get("/today")
def get_today_double_parlay(
    db: Session = Depends(get_db),
    service: DoubleParlayService = Depends(get_service)
):
    """
    获取今日双选2串1概况
    """
    result = service.get_matches_with_recommendation(db)
    
    recommended = [m for m in result["matches"] if m["recommended"]]
    
    return {
        "period": result["period"],
        "total_matches": result["total_matches"],
        "recommended_count": len(recommended),
        "recommended_matches": recommended[:10]
    }


@router.post("/generate")
def generate_double_parlay(
    db: Session = Depends(get_db),
    service: DoubleParlayService = Depends(get_service)
):
    """
    生成双选2串1投注计划
    """
    return service.generate_double_parlay(db)


@router.get("/config")
def get_config(
    service: DoubleParlayService = Depends(get_service)
):
    """获取双选2串1配置"""
    return service.get_config()


@router.put("/config")
def update_config(
    data: dict,
    db: Session = Depends(get_db),
    service: DoubleParlayService = Depends(get_service)
):
    """更新双选2串1配置"""
    return service.update_config(data)


@router.get("/records")
def get_records(
    db: Session = Depends(get_db),
    service: DoubleParlayService = Depends(get_service),
    limit: int = 50,
    status: Optional[str] = None
):
    """
    获取双选2串1历史记录
    """
    return service.get_records(db, limit, status)


@router.get("/stats")
def get_stats(
    db: Session = Depends(get_db),
    service: DoubleParlayService = Depends(get_service)
):
    """
    获取双选2串1统计数据
    """
    return service.get_stats(db)
