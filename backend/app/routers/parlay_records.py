"""
2串1记录API路由
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

from app.database import SessionLocal
from app.models.parlay_record import ParlayRecord
from app.models.team import Match, MatchStatus

router = APIRouter(prefix="/parlay-records", tags=["2串1记录"])


class ParlayRecordCreate(BaseModel):
    """创建2串1记录"""
    combo_id: str
    combo_type: str
    total_odds: float
    confidence: float
    matches: List[dict]
    stake: float = 1.0
    note: Optional[str] = None


class ParlayRecordUpdate(BaseModel):
    """更新2串1记录（结算）"""
    status: str  # won/lost/half
    profit: Optional[float] = None


@router.get("/")
async def get_records(
    status: Optional[str] = Query(None, description="筛选状态: pending/won/lost"),
    limit: int = Query(50, description="返回数量"),
):
    """获取2串1记录列表"""
    db = SessionLocal()
    try:
        query = db.query(ParlayRecord)
        
        if status:
            query = query.filter(ParlayRecord.status == status)
        
        records = query.order_by(ParlayRecord.created_at.desc()).limit(limit).all()
        
        return {
            "records": [
                {
                    "id": r.id,
                    "combo_id": r.combo_id,
                    "combo_type": r.combo_type,
                    "total_odds": r.total_odds,
                    "confidence": r.confidence,
                    "matches": r.matches,
                    "status": r.status,
                    "stake": r.stake,
                    "profit": r.profit,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                    "settled_at": r.settled_at.isoformat() if r.settled_at else None,
                    "note": r.note,
                }
                for r in records
            ],
            "total": len(records),
        }
    finally:
        db.close()


@router.post("/")
async def create_record(record: ParlayRecordCreate):
    """创建2串1投注记录"""
    db = SessionLocal()
    try:
        # 检查是否已存在
        existing = db.query(ParlayRecord).filter(ParlayRecord.combo_id == record.combo_id).first()
        if existing:
            raise HTTPException(status_code=400, detail="该组合已存在")
        
        # 创建记录
        db_record = ParlayRecord(
            combo_id=record.combo_id,
            combo_type=record.combo_type,
            total_odds=record.total_odds,
            confidence=record.confidence,
            matches=record.matches,
            stake=record.stake,
            status="pending",
            note=record.note,
        )
        db.add(db_record)
        db.commit()
        db.refresh(db_record)
        
        return {"message": "记录创建成功", "id": db_record.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@router.put("/{record_id}/settle")
async def settle_record(record_id: int, update: ParlayRecordUpdate):
    """结算2串1记录"""
    db = SessionLocal()
    try:
        record = db.query(ParlayRecord).filter(ParlayRecord.id == record_id).first()
        if not record:
            raise HTTPException(status_code=404, detail="记录不存在")
        
        if record.status != "pending":
            raise HTTPException(status_code=400, detail="该记录已结算")
        
        record.status = update.status
        if update.profit is not None:
            record.profit = update.profit
        else:
            # 自动计算盈利
            if update.status == "won":
                record.profit = record.stake * (record.total_odds - 1)
            elif update.status == "lost":
                record.profit = -record.stake
            elif update.status == "half":
                record.profit = record.stake * (record.total_odds - 1) / 2
        
        record.settled_at = datetime.now()
        db.commit()
        
        return {"message": "结算成功", "profit": record.profit}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@router.get("/stats")
async def get_stats():
    """获取2串1统计信息"""
    db = SessionLocal()
    try:
        # 基本统计
        total = db.query(ParlayRecord).count()
        pending = db.query(ParlayRecord).filter(ParlayRecord.status == "pending").count()
        won = db.query(ParlayRecord).filter(ParlayRecord.status == "won").count()
        lost = db.query(ParlayRecord).filter(ParlayRecord.status == "lost").count()
        
        # 计算总盈利
        total_profit = db.query(ParlayRecord).all()
        profit_sum = sum(r.profit for r in total_profit if r.profit)
        
        # 按类型统计
        type_stats = {}
        for combo_type in ["value_bet", "cold_surprise", "mixed", "normal"]:
            type_total = db.query(ParlayRecord).filter(ParlayRecord.combo_type == combo_type).count()
            type_won = db.query(ParlayRecord).filter(
                ParlayRecord.combo_type == combo_type,
                ParlayRecord.status == "won"
            ).count()
            type_stats[combo_type] = {
                "total": type_total,
                "won": type_won,
                "hit_rate": type_won / type_total * 100 if type_total > 0 else 0,
            }
        
        # 命中率
        settled = total - pending
        hit_rate = won / settled * 100 if settled > 0 else 0
        
        return {
            "total": total,
            "pending": pending,
            "won": won,
            "lost": lost,
            "settled": settled,
            "hit_rate": round(hit_rate, 2),
            "total_profit": round(profit_sum, 2),
            "by_type": type_stats,
        }
    finally:
        db.close()


@router.delete("/{record_id}")
async def delete_record(record_id: int):
    """删除2串1记录"""
    db = SessionLocal()
    try:
        record = db.query(ParlayRecord).filter(ParlayRecord.id == record_id).first()
        if not record:
            raise HTTPException(status_code=404, detail="记录不存在")
        
        db.delete(record)
        db.commit()
        
        return {"message": "删除成功"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()
