"""
ELO管理API路由
提供动态ELO的查询和管理功能
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.database import get_db
from app.services.dynamic_elo import DynamicEloCalculator

router = APIRouter(prefix="/elo", tags=["ELO管理"])


class ELOUpdateRequest(BaseModel):
    """手动更新ELO请求"""
    home_team: str
    away_team: str
    home_score: int
    away_score: int
    league: str = "unknown"
    season: Optional[str] = None


class BatchELOResult(BaseModel):
    """批量更新结果"""
    total: int
    updated: int
    errors: int
    updates: List[dict]


@router.get("/team/{team_name}")
def get_team_elo(team_name: str, db: Session = Depends(get_db)):
    """获取球队当前ELO"""
    calc = DynamicEloCalculator(db)
    result = calc.get_team_elo(team_name)

    if not result:
        raise HTTPException(status_code=404, detail=f"球队 '{team_name}' 未找到")

    return result


@router.get("/league/{league}")
def get_league_rankings(league: str, limit: int = 20, db: Session = Depends(get_db)):
    """获取联赛ELO排名"""
    calc = DynamicEloCalculator(db)
    rankings = calc.get_league_rankings(league, limit)

    return {
        "league": league,
        "count": len(rankings),
        "rankings": rankings
    }


@router.post("/update")
def update_single_elo(request: ELOUpdateRequest, db: Session = Depends(get_db)):
    """手动更新单场比赛的ELO"""
    calc = DynamicEloCalculator(db)

    # 自动计算赛季
    season = request.season
    if not season:
        year = datetime.now().year
        season = f"{year}-{year + 1}" if datetime.now().month >= 8 else f"{year - 1}-{year}"

    result = calc.update_elo_from_result(
        home_team_name=request.home_team,
        away_team_name=request.away_team,
        home_score=request.home_score,
        away_score=request.away_score,
        league=request.league,
        season=season
    )

    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "更新失败"))

    return {
        "success": True,
        "message": f"ELO已更新: {request.home_team} {request.home_score}:{request.away_score} {request.away_team}",
        "details": result
    }


@router.post("/batch-update")
def batch_update_elo(
    results: List[dict],
    league: str,
    season: str,
    db: Session = Depends(get_db)
):
    """批量更新多场比赛的ELO

    请求体示例:
    {
        "results": [
            {"home_team": "蔚山现代", "away_team": "全北现代", "home_score": 2, "away_score": 1},
            {"home_team": "济州SK", "away_team": "FC首尔", "home_score": 1, "away_score": 1}
        ],
        "league": "K联赛",
        "season": "2024-2025"
    }
    """
    calc = DynamicEloCalculator(db)
    result = calc.batch_update_from_results(results, league, season)

    return {
        "success": True,
        "message": f"批量更新完成: {result['updated']}/{result['total']} 场成功",
        "details": result
    }


@router.get("/history/{team_name}")
def get_elo_history(team_name: str, limit: int = 20, db: Session = Depends(get_db)):
    """获取球队ELO历史"""
    from app.models.team import Team, TeamEloHistory

    team = db.query(Team).filter(Team.name == team_name).first()
    if not team:
        raise HTTPException(status_code=404, detail=f"球队 '{team_name}' 未找到")

    history = db.query(TeamEloHistory).filter(
        TeamEloHistory.team_id == team.id
    ).order_by(TeamEloHistory.collected_at.desc()).limit(limit).all()

    return {
        "team": team_name,
        "current_elo": team.elo_rating,
        "history": [
            {
                "elo": h.elo_rating,
                "season": h.season,
                "date": h.collected_at.isoformat() if h.collected_at else None,
                "source": h.source
            }
            for h in history
        ]
    }


@router.post("/rebuild")
def rebuild_elo_from_history(
    league: str,
    season: str,
    results: List[dict],
    db: Session = Depends(get_db)
):
    """从历史比赛重建ELO

    将清空现有ELO，按历史顺序重新计算
    """
    from app.models.team import Team, TeamEloHistory

    # 获取该联赛所有球队
    teams = db.query(Team).filter(Team.league == league).all()
    team_elo_map = {t.name: t.elo_rating or 1500 for t in teams}

    # 清空该赛季的历史记录
    db.query(TeamEloHistory).filter(TeamEloHistory.season == season).delete()

    updated_teams = {}

    for result in results:
        home = result["home_team"]
        away = result["away_team"]
        home_score = result["home_score"]
        away_score = result["away_score"]

        # 获取或初始化ELO
        home_elo = updated_teams.get(home, team_elo_map.get(home, 1500))
        away_elo = updated_teams.get(away, team_elo_map.get(away, 1500))

        # 计算新ELO (简化版，无主场加成)
        k = 24
        expected_home = 1 / (1 + 10 ** ((away_elo - home_elo) / 400))

        if home_score > away_score:
            home_actual, away_actual = 1.0, 0.0
        elif home_score < away_score:
            home_actual, away_actual = 0.0, 1.0
        else:
            home_actual, away_actual = 0.5, 0.5

        new_home_elo = round(home_elo + k * (home_actual - expected_home), 1)
        new_away_elo = round(away_elo + k * (away_actual - (1 - expected_home)), 1)

        updated_teams[home] = new_home_elo
        updated_teams[away] = new_away_elo

    # 更新数据库
    for team_name, elo in updated_teams.items():
        team = db.query(Team).filter(Team.name == team_name).first()
        if team:
            team.elo_rating = elo
            team.elo_season = season
            team.elo_updated_at = datetime.now()
            team.elo_source = "rebuilt"

    db.commit()

    return {
        "success": True,
        "message": f"已重建 {len(updated_teams)} 支球队的ELO",
        "teams": updated_teams
    }
