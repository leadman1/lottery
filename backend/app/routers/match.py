from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import case
from typing import List

from app.database import get_db
from app.models.team import Match, MatchStatus, Team
from app.models.odds import Odds
from app.schemas.match import MatchCreate, MatchResult, MatchResponse, OddsResponse

router = APIRouter(prefix="/matches", tags=["比赛管理"])


@router.get("/")
def get_matches(
    league: str = None,
    status: str = None,
    sort: str = "time_desc",  # time_asc, time_desc, num_asc, num_desc
    db: Session = Depends(get_db),
):
    """获取比赛列表
    
    sort参数说明:
    - time_desc: 按开赛时间降序（默认，最新在前）
    - time_asc: 按开赛时间升序（最早在前）
    - num_asc: 按竞彩编号升序（如：周四001, 周五001, 周六001...）
    - num_desc: 按竞彩编号降序
    """
    query = db.query(Match)
    if league:
        query = query.filter(Match.league == league)
    if status:
        query = query.filter(Match.status == status)
    
    # 竞彩正确顺序：周六 → 周日 → 周一 → 周二 → 周三 → 周四 → 周五
    day_order = case(
        (Match.match_num.like('周六%'), 1),
        (Match.match_num.like('周日%'), 2),
        (Match.match_num.like('周一%'), 3),
        (Match.match_num.like('周二%'), 4),
        (Match.match_num.like('周三%'), 5),
        (Match.match_num.like('周四%'), 6),
        (Match.match_num.like('周五%'), 7),
        else_=8
    )
    
    # 排序
    if sort == "time_asc":
        query = query.order_by(Match.match_time.asc())
    elif sort == "time_desc":
        query = query.order_by(Match.match_time.desc())
    elif sort == "num_asc":
        # 按竞彩编号升序（正确顺序：周六 → 周日 → 周一...）
        query = query.order_by(day_order, Match.match_num.asc().nullslast())
    elif sort == "num_desc":
        # 按竞彩编号降序
        query = query.order_by(day_order.desc(), Match.match_num.desc().nullslast())
    else:
        query = query.order_by(Match.match_time.desc())
    
    matches = query.all()
    
    # 转换为响应格式，添加球队名称和赔率摘要
    result = []
    for m in matches:
        home_team = db.query(Team).filter(Team.id == m.home_team_id).first()
        away_team = db.query(Team).filter(Team.id == m.away_team_id).first()
        
        # 获取赔率摘要
        odds = db.query(Odds).filter(Odds.match_id == m.id).first()
        odds_summary = None
        if odds:
            odds_summary = {
                "home_win": odds.home_win,
                "draw": odds.draw,
                "away_win": odds.away_win,
                "handicap": odds.handicap,
                "handicap_home": odds.handicap_home,
                "has_score_odds": bool(odds.score_odds),
                "has_total_goals": bool(odds.total_goals_odds),
                "has_half_full": bool(odds.half_full_odds),
            }
        
        # 获取伤停人数（简化版）
        injury_count = 0
        
        result.append({
            "id": m.id,
            "league": m.league,
            "round": m.round,
            "period": m.period or "",  # 期次（如：260811）
            "match_num": m.match_num,  # 竞彩编号（如：周六008）
            "match_time": m.match_time.isoformat() if m.match_time else None,
            "status": m.status.value if hasattr(m.status, 'value') else str(m.status),
            "home_score": m.home_score,
            "away_score": m.away_score,
            "home_team": home_team.name if home_team else "未知",
            "away_team": away_team.name if away_team else "未知",
            "odds_summary": odds_summary,
            "injury_count": injury_count,
        })
    
    return result


@router.get("/{match_id}", response_model=MatchResponse)
def get_match(match_id: int, db: Session = Depends(get_db)):
    """获取比赛详情"""
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="比赛不存在")
    return match


@router.post("/", response_model=MatchResponse)
def create_match(match: MatchCreate, db: Session = Depends(get_db)):
    """创建比赛"""
    db_match = Match(**match.model_dump())
    db.add(db_match)
    db.commit()
    db.refresh(db_match)
    return db_match


@router.put("/{match_id}/result", response_model=MatchResponse)
def update_result(match_id: int, result: MatchResult, db: Session = Depends(get_db)):
    """更新比赛结果"""
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="比赛不存在")
    match.home_score = result.home_score
    match.away_score = result.away_score
    match.status = MatchStatus.FINISHED
    db.commit()
    db.refresh(match)
    return match


@router.get("/{match_id}/odds", response_model=List[OddsResponse])
def get_odds(match_id: int, db: Session = Depends(get_db)):
    """获取比赛赔率"""
    return db.query(Odds).filter(Odds.match_id == match_id).all()
