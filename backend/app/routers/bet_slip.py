from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from collections import defaultdict

from app.database import get_db
from app.models import BetSlip, BetSelection, Match, Odds, Prediction

router = APIRouter(prefix="/bet-slips", tags=["投注选单"])


# ==================== Schema ====================

class SelectionItem(BaseModel):
    """单个投注选项"""
    match_id: int
    bet_type: str
    odds: float


class BetSlipCreate(BaseModel):
    """创建投注单"""
    selections: List[SelectionItem]
    stake: float = 10.0
    unit_price: float = 2.0
    name: Optional[str] = None


class BetSlipUpdate(BaseModel):
    """更新投注单"""
    stake: Optional[float] = None
    unit_price: Optional[float] = None
    name: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class SelectionResponse(BaseModel):
    """投注选项响应"""
    id: int
    match_id: int
    match_info: dict
    bet_type: str
    odds: float
    selection_group: Optional[str] = None

    class Config:
        from_attributes = True


class BetSlipResponse(BaseModel):
    """投注单响应"""
    id: int
    name: Optional[str]
    stake: float
    unit_price: float
    status: str
    selections_count: int
    total_bets: int
    total_odds: Optional[float]
    min_odds: Optional[float]
    max_odds: Optional[float]
    potential_win_min: Optional[float]
    potential_win_max: Optional[float]
    notes: Optional[str]
    selections: List[SelectionResponse]
    created_at: datetime

    class Config:
        from_attributes = True


# ==================== API ====================

@router.post("/", response_model=BetSlipResponse)
def create_bet_slip(data: BetSlipCreate, db: Session = Depends(get_db)):
    """创建投注单"""
    if not data.selections:
        raise HTTPException(status_code=400, detail="至少需要选择一个投注")

    # 创建投注单
    slip = BetSlip(
        name=data.name or "容错投注",
        stake=data.stake,
        unit_price=data.unit_price,
        status="pending",
    )
    db.add(slip)
    db.flush()

    # 创建选择项（同一场比赛的选项归为同一组）
    match_groups = defaultdict(list)
    for s in data.selections:
        match_groups[s.match_id].append(s)
    
    group_counter = 0
    for match_id, options in match_groups.items():
        group_counter += 1
        group_id = f"group_{group_counter}"
        for opt in options:
            selection = BetSelection(
                slip_id=slip.id,
                match_id=opt.match_id,
                bet_type=opt.bet_type,
                odds=opt.odds,
                selection_group=group_id,
            )
            db.add(selection)

    # 计算统计数据
    _recalculate_slip(slip, db)

    db.commit()
    db.refresh(slip)
    return _build_slip_response(slip, db)


@router.get("/", response_model=List[BetSlipResponse])
def get_bet_slips(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """获取所有投注单"""
    query = db.query(BetSlip)
    if status:
        query = query.filter(BetSlip.status == status)
    slips = query.order_by(BetSlip.created_at.desc()).all()
    return [_build_slip_response(s, db) for s in slips]


@router.get("/{slip_id}", response_model=BetSlipResponse)
def get_bet_slip(slip_id: int, db: Session = Depends(get_db)):
    """获取单个投注单"""
    slip = db.query(BetSlip).filter(BetSlip.id == slip_id).first()
    if not slip:
        raise HTTPException(status_code=404, detail="投注单不存在")
    return _build_slip_response(slip, db)


@router.put("/{slip_id}", response_model=BetSlipResponse)
def update_bet_slip(
    slip_id: int,
    data: BetSlipUpdate,
    db: Session = Depends(get_db),
):
    """更新投注单"""
    slip = db.query(BetSlip).filter(BetSlip.id == slip_id).first()
    if not slip:
        raise HTTPException(status_code=404, detail="投注单不存在")

    if data.stake is not None:
        slip.stake = data.stake
    if data.unit_price is not None:
        slip.unit_price = data.unit_price
    if data.name is not None:
        slip.name = data.name
    if data.status is not None:
        slip.status = data.status
    if data.notes is not None:
        slip.notes = data.notes

    # 重新计算
    _recalculate_slip(slip, db)

    db.commit()
    db.refresh(slip)
    return _build_slip_response(slip, db)


@router.delete("/{slip_id}")
def delete_bet_slip(slip_id: int, db: Session = Depends(get_db)):
    """删除投注单"""
    slip = db.query(BetSlip).filter(BetSlip.id == slip_id).first()
    if not slip:
        raise HTTPException(status_code=404, detail="投注单不存在")

    db.delete(slip)
    db.commit()
    return {"message": "删除成功"}


@router.post("/quick-add")
def quick_add_selection(
    match_id: int,
    bet_type: str,
    db: Session = Depends(get_db),
):
    """快速添加一个选择到当前投注单"""
    # 获取比赛和赔率
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="比赛不存在")

    odds = db.query(Odds).filter(Odds.match_id == match_id).first()
    if not odds:
        raise HTTPException(status_code=400, detail="该比赛暂无赔率")

    # 获取对应赔率
    odd_value = _get_odds_value(odds, bet_type)
    if not odd_value:
        raise HTTPException(status_code=400, detail=f"该投注类型暂无赔率")

    # 查找或创建pending投注单
    slip = db.query(BetSlip).filter(
        BetSlip.status == "pending"
    ).order_by(BetSlip.created_at.desc()).first()

    if not slip:
        slip = BetSlip(
            name="容错投注",
            stake=10.0,
            unit_price=2.0,
            status="pending",
        )
        db.add(slip)
        db.flush()

    # 检查该比赛是否已存在选项，确定组ID
    existing_selections = db.query(BetSelection).filter(
        BetSelection.slip_id == slip.id,
        BetSelection.match_id == match_id
    ).all()

    if existing_selections:
        group_id = existing_selections[0].selection_group
    else:
        # 新建一个组
        existing_groups = db.query(BetSelection).filter(
            BetSelection.slip_id == slip.id
        ).distinct(BetSelection.selection_group).all()
        group_count = len(set(s.selection_group for s in existing_groups))
        group_id = f"group_{group_count + 1}"

    # 添加选择
    selection = BetSelection(
        slip_id=slip.id,
        match_id=match_id,
        bet_type=bet_type,
        odds=odd_value,
        selection_group=group_id,
    )
    
    # 检测是否为价值投注（发现）
    is_value_bet, value_ev = _check_value_bet(db, match_id, bet_type, odd_value)
    selection.is_value_bet = 1 if is_value_bet else 0
    selection.value_bet_ev = value_ev
    
    db.add(selection)

    # 重新计算
    _recalculate_slip(slip, db)

    db.commit()
    db.refresh(slip)
    return _build_slip_response(slip, db)


@router.delete("/{slip_id}/selections/{selection_id}")
def delete_selection(
    slip_id: int,
    selection_id: int,
    db: Session = Depends(get_db),
):
    """删除投注单中的单个选择"""
    selection = db.query(BetSelection).filter(
        BetSelection.id == selection_id,
        BetSelection.slip_id == slip_id
    ).first()
    if not selection:
        raise HTTPException(status_code=404, detail="选择不存在")

    db.delete(selection)

    # 重新计算
    slip = db.query(BetSlip).filter(BetSlip.id == slip_id).first()
    if slip:
        _recalculate_slip(slip, db)

    db.commit()
    return {"message": "删除成功"}


@router.delete("/clear-all")
def clear_all_slips(db: Session = Depends(get_db)):
    """清空所有投注单"""
    db.query(BetSlip).delete()
    db.commit()
    return {"message": "清空成功"}


# ==================== Helper ====================

def _get_odds_value(odds: Odds, bet_type: str) -> Optional[float]:
    """获取对应投注类型的赔率值"""
    mapping = {
        "home_win": odds.home_win,
        "draw": odds.draw,
        "away_win": odds.away_win,
        "handicap_home_win": odds.handicap_home,
        "handicap_draw": odds.handicap_draw,
        "handicap_away_win": odds.handicap_away,
    }
    return mapping.get(bet_type)


def _recalculate_slip(slip: BetSlip, db: Session):
    """重新计算投注单"""
    selections = db.query(BetSelection).filter(
        BetSelection.slip_id == slip.id
    ).all()

    if not selections:
        slip.selections_count = 0
        slip.total_bets = 1
        slip.total_odds = None
        slip.min_odds = None
        slip.max_odds = None
        slip.potential_win_min = None
        slip.potential_win_max = None
        slip.name = "容错投注"
        return

    # 按组统计每组的选项数
    groups = defaultdict(list)
    for s in selections:
        groups[s.selection_group].append(s)

    slip.selections_count = len(groups)  # 场次数

    # 计算总注数 = 各组选项数的乘积
    total_bets = 1
    all_odds = []
    value_bet_count = 0
    for group_id, group_selections in groups.items():
        total_bets *= len(group_selections)
        all_odds.extend([s.odds for s in group_selections])
        value_bet_count += sum(1 for s in group_selections if s.is_value_bet)

    slip.total_bets = total_bets
    slip.value_bet_count = value_bet_count

    if all_odds:
        slip.min_odds = min(all_odds)
        slip.max_odds = max(all_odds)
        slip.total_odds = round(sum(all_odds) / len(all_odds), 2)
    else:
        slip.total_odds = None
        slip.min_odds = None
        slip.max_odds = None

    # 计算预期收益范围
    slip.potential_win_min = round(slip.unit_price * slip.min_odds * total_bets, 2) if slip.min_odds else None
    slip.potential_win_max = round(slip.unit_price * slip.max_odds * total_bets, 2) if slip.max_odds else None

    # 更新名称
    slip.name = f"{len(groups)}串{total_bets}注"


def _build_slip_response(slip: BetSlip, db: Session) -> dict:
    """构建投注单响应"""
    selections = []
    for s in slip.selections:
        match = db.query(Match).filter(Match.id == s.match_id).first()

        match_info = {}
        if match:
            match_info = {
                "league": match.league,
                "round": match.round,
                "match_time": match.match_time.isoformat() if match.match_time else None,
                "home_team": match.home_team.name if match.home_team else "?",
                "away_team": match.away_team.name if match.away_team else "?",
                "home_score": match.home_score,
                "away_score": match.away_score,
                "status": match.status.value if hasattr(match.status, 'value') else str(match.status),
            }

        selections.append({
            "id": s.id,
            "match_id": s.match_id,
            "match_info": match_info,
            "bet_type": s.bet_type,
            "odds": s.odds,
            "selection_group": s.selection_group,
            "is_value_bet": bool(s.is_value_bet),
            "value_bet_ev": s.value_bet_ev,
        })

    return {
        "id": slip.id,
        "name": slip.name,
        "stake": slip.stake,
        "unit_price": slip.unit_price,
        "status": slip.status,
        "selections_count": slip.selections_count,
        "total_bets": slip.total_bets,
        "value_bet_count": slip.value_bet_count or 0,
        "total_odds": slip.total_odds,
        "min_odds": slip.min_odds,
        "max_odds": slip.max_odds,
        "potential_win_min": slip.potential_win_min,
        "potential_win_max": slip.potential_win_max,
        "notes": slip.notes,
        "selections": selections,
        "created_at": slip.created_at,
    }


# ==================== 统计API ====================

@router.get("/statistics/summary")
def get_bet_statistics(db: Session = Depends(get_db)):
    """获取投注统计汇总"""
    # 获取所有已结算的投注单（placed, won, lost状态）
    settled_slips = db.query(BetSlip).filter(
        BetSlip.status.in_(["placed", "won", "lost"])
    ).all()
    
    # 基础统计
    total_bets = len(settled_slips)
    total_stake = sum(s.stake for s in settled_slips)
    won_count = sum(1 for s in settled_slips if s.status == "won")
    lost_count = sum(1 for s in settled_slips if s.status == "lost")
    
    # 计算中奖金额（简化版：根据最大赔率估算）
    total_win_amount = 0
    for s in settled_slips:
        if s.status == "won" and s.potential_win_max:
            # 用最大赔率估算中奖金额
            total_win_amount += s.potential_win_max * 0.7  # 简化估算
    
    # 计算命中率
    hit_rate = (won_count / total_bets * 100) if total_bets > 0 else 0
    
    # 计算EV（期望值）
    # EV = (盈利/亏损) / 总投注
    profit = total_win_amount - total_stake
    ev = (profit / total_stake * 100) if total_stake > 0 else 0
    
    # ROI（投资回报率）
    roi = (profit / total_stake * 100) if total_stake > 0 else 0
    
    return {
        "total_bets": total_bets,
        "won_count": won_count,
        "lost_count": lost_count,
        "pending_count": db.query(BetSlip).filter(BetSlip.status == "pending").count(),
        "total_stake": round(total_stake, 2),
        "total_win_amount": round(total_win_amount, 2),
        "profit": round(profit, 2),
        "hit_rate": round(hit_rate, 2),
        "ev": round(ev, 2),
        "roi": round(roi, 2),
    }


def _check_value_bet(db: Session, match_id: int, bet_type: str, odds_value: float) -> tuple:
    """
    检测是否为价值投注
    返回: (是否为价值投注, EV值)
    """
    # 获取该比赛的最新预测
    prediction = db.query(Prediction).filter(
        Prediction.match_id == match_id
    ).order_by(Prediction.created_at.desc()).first()
    
    if not prediction:
        return False, None
    
    # 获取模型概率
    prob_map = {
        "home_win": prediction.home_win_prob,
        "draw": prediction.draw_prob,
        "away_win": prediction.away_win_prob,
    }
    
    model_prob = prob_map.get(bet_type)
    if not model_prob:
        return False, None
    
    # 计算赔率隐含概率
    implied_prob = 1.0 / odds_value if odds_value > 0 else 0
    
    # 计算EV = 模型概率 × 赔率 - 1
    ev = model_prob * odds_value - 1
    
    # 如果EV > 5%，认为是价值投注
    is_value_bet = ev > 0.05
    
    return is_value_bet, round(ev * 100, 2)  # 返回百分比形式的EV


@router.get("/statistics/value-bets")
def get_value_bet_statistics(db: Session = Depends(get_db)):
    """获取价值投注（发现）的专门统计"""
    # 获取所有已结算的投注单中的价值投注选择
    settled_slips = db.query(BetSlip).filter(
        BetSlip.status.in_(["placed", "won", "lost"])
    ).all()
    
    value_selections = []
    normal_selections = []
    
    for slip in settled_slips:
        for sel in slip.selections:
            if sel.is_value_bet:
                value_selections.append(sel)
            else:
                normal_selections.append(sel)
    
    # 计算价值投注的统计
    value_won = sum(1 for s in value_selections if slip.status == "won" for slip in [db.query(BetSlip).filter(BetSlip.id == s.slip_id).first()] if slip and slip.status == "won")
    
    # 简化：按投注单状态统计
    value_bet_slips = db.query(BetSlip).filter(
        BetSlip.status.in_(["placed", "won", "lost"]),
        BetSlip.value_bet_count > 0
    ).all()
    
    value_total = len(value_bet_slips)
    value_won_count = sum(1 for s in value_bet_slips if s.status == "won")
    value_lost_count = sum(1 for s in value_bet_slips if s.status == "lost")
    value_stake = sum(s.stake for s in value_bet_slips)
    
    # 获取价值投注的赔率统计
    all_value_selections = db.query(BetSelection).filter(
        BetSelection.is_value_bet == 1
    ).all()
    
    value_odds = [s.odds for s in all_value_selections if s.odds]
    avg_value_odds = sum(value_odds) / len(value_odds) if value_odds else 0
    min_value_odds = min(value_odds) if value_odds else 0
    max_value_odds = max(value_odds) if value_odds else 0
    
    # 计算命中率
    value_hit_rate = (value_won_count / value_total * 100) if value_total > 0 else 0
    
    # 正常投注统计
    normal_bet_slips = db.query(BetSlip).filter(
        BetSlip.status.in_(["placed", "won", "lost"]),
        BetSlip.value_bet_count == 0
    ).all()
    
    normal_total = len(normal_bet_slips)
    normal_won = sum(1 for s in normal_bet_slips if s.status == "won")
    normal_stake = sum(s.stake for s in normal_bet_slips)
    normal_hit_rate = (normal_won / normal_total * 100) if normal_total > 0 else 0
    
    return {
        "value_bets": {
            "total": value_total,
            "won": value_won_count,
            "lost": value_lost_count,
            "hit_rate": round(value_hit_rate, 2),
            "stake": round(value_stake, 2),
            "avg_odds": round(avg_value_odds, 2),
            "min_odds": round(min_value_odds, 2),
            "max_odds": round(max_value_odds, 2),
        },
        "normal_bets": {
            "total": normal_total,
            "won": normal_won,
            "hit_rate": round(normal_hit_rate, 2),
            "stake": round(normal_stake, 2),
        },
    }
