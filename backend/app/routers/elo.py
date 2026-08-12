"""
ELO评分相关API路由
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from app.database import get_db
from app.models.team import Team, TeamEloHistory
from app.services.elo_fetcher import EloFetcher
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/elo", tags=["ELO评分"])


@router.get("/teams")
async def get_teams_with_elo(
    league: Optional[str] = Query(None, description="联赛筛选"),
    db: Session = Depends(get_db)
):
    """获取球队列表（含ELO评分）"""
    query = db.query(Team)
    
    if league:
        query = query.filter(Team.league == league)
    
    teams = query.order_by(Team.elo_rating.desc()).all()
    
    return {
        "total": len(teams),
        "teams": [
            {
                "id": t.id,
                "name": t.name,
                "short_name": t.short_name,
                "league": t.league,
                "country": t.country,
                "elo_rating": t.elo_rating,
                "elo_season": t.elo_season,
                "elo_updated_at": t.elo_updated_at.isoformat() if t.elo_updated_at else None,
                "elo_source": t.elo_source,
            }
            for t in teams
        ]
    }


@router.get("/team/{team_id}/history")
async def get_team_elo_history(
    team_id: int,
    db: Session = Depends(get_db)
):
    """获取球队ELO历史记录"""
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="球队不存在")
    
    fetcher = EloFetcher(db)
    history = fetcher.get_team_elo_history(team_id)
    
    return {
        "team_id": team_id,
        "team_name": team.name,
        "current_elo": team.elo_rating,
        "history": history
    }


@router.post("/fetch/team/{team_id}")
async def fetch_team_elo(
    team_id: int,
    season: str = Query("2024-2025", description="赛季"),
    db: Session = Depends(get_db)
):
    """采集单个球队的ELO评分"""
    fetcher = EloFetcher(db)
    result = fetcher.fetch_and_update_team(team_id, season)
    
    if not result:
        raise HTTPException(status_code=404, detail="无法获取球队ELO数据，请检查球队英文名映射")
    
    if result.get('skipped'):
        return {
            "success": True,
            "message": f"{result['team_name']} 赛季{season}数据未变化，无需更新",
            "skipped": True,
            "data": result
        }
    
    return {
        "success": True,
        "message": f"成功更新 {result['team_name']} 的ELO评分",
        "data": result
    }


@router.post("/fetch/league/{league}")
async def fetch_league_elo(
    league: str,
    season: str = Query("2024-2025", description="赛季"),
    db: Session = Depends(get_db)
):
    """采集某个联赛所有球队的ELO评分"""
    fetcher = EloFetcher(db)
    results = fetcher.fetch_and_update_league(league, season)
    
    return {
        "success": True,
        "message": f"成功更新 {len(results)} 个球队的ELO评分",
        "league": league,
        "season": season,
        "updated_teams": results
    }


@router.post("/fetch/all")
async def fetch_all_elo(
    season: str = Query("2024-2025", description="赛季"),
    db: Session = Depends(get_db)
):
    """采集所有球队的ELO评分"""
    fetcher = EloFetcher(db)
    result = fetcher.update_all_teams(season)
    
    return {
        "success": True,
        "message": f"采集完成：更新 {result['updated']} 个，跳过 {result.get('skipped', 0)} 个（数据未变）",
        "season": season,
        "total_updated": result['updated'],
        "total_skipped": result.get('skipped', 0),
        "total_teams": result['total_teams']
    }


@router.get("/leagues")
async def get_leagues(db: Session = Depends(get_db)):
    """获取所有联赛列表"""
    leagues = db.query(Team.league).distinct().all()
    return {
        "leagues": [l[0] for l in leagues if l[0]]
    }
