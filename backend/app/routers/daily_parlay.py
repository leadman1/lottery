"""
每日2串1自动投注 API 路由
"""
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.daily_parlay import get_daily_parlay_service

router = APIRouter(prefix="/daily-parlay", tags=["每日2串1"])


class DailyParlayConfigRequest(BaseModel):
    """配置请求"""
    bet_mode: Optional[str] = None        # fixed / recovery
    base_stake: Optional[float] = None
    target_profit: Optional[float] = None
    max_round_losses: Optional[int] = None


@router.get("/today")
def get_today(
    date_str: str = Query(None, alias="date", description="日期 YYYY-MM-DD，默认今天"),
    db: Session = Depends(get_db),
):
    """获取今日组合 + 轮次状态 + 资金策略信息"""
    service = get_daily_parlay_service()
    return service.get_today(db, date_str)


@router.post("/generate")
def generate(
    date_str: str = Query(None, alias="date", description="日期 YYYY-MM-DD，默认今天"),
    db: Session = Depends(get_db),
):
    """手动生成每日2串1（幂等）"""
    service = get_daily_parlay_service()
    return service.generate_daily_parlay(db, date_str)


@router.post("/settle")
def settle(db: Session = Depends(get_db)):
    """手动触发待结算记录结算"""
    service = get_daily_parlay_service()
    return service.settle_pending(db)


@router.get("/records")
def get_records(
    limit: int = Query(100, le=500),
    db: Session = Depends(get_db),
):
    """历史台账"""
    service = get_daily_parlay_service()
    return {"records": service.get_records(db, limit)}


@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    """台账统计"""
    service = get_daily_parlay_service()
    return service.get_stats(db)


@router.get("/config")
def get_config():
    """获取配置"""
    return get_daily_parlay_service().get_config()


@router.get("/candidates")
def get_candidates(
    date_str: str = Query(None, alias="date", description="日期 YYYY-MM-DD，默认今天"),
    db: Session = Depends(get_db),
):
    """获取候选比赛详情（含档位评估），用于审核组单逻辑"""
    service = get_daily_parlay_service()
    return service.get_candidates(db, date_str)


@router.post("/config")
def update_config(req: DailyParlayConfigRequest):
    """更新配置（模式切换/基础额/止损上限）"""
    data = {k: v for k, v in req.dict().items() if v is not None}
    if "bet_mode" in data and data["bet_mode"] not in ("fixed", "recovery"):
        return {"success": False, "message": "bet_mode 必须为 fixed 或 recovery"}
    service = get_daily_parlay_service()
    return {"success": True, "config": service.update_config(data)}
