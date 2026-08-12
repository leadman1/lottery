"""
独立Elo评分系统 - API路由
"""
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.league_elo import LeagueElo, LeagueEloHistory, LeagueEloConfig
from app.services.independent_elo import IndependentEloCalculator
from app.services.elo_history_initializer import EloHistoryInitializer
from app.services.elo_updater import EloUpdater

router = APIRouter(prefix="/elo-system", tags=["独立Elo系统"])


# ==================== 联赛配置 ====================

@router.get("/configs")
def get_all_configs(db: Session = Depends(get_db)):
    """获取所有联赛的Elo配置"""
    configs = db.query(LeagueEloConfig).all()
    return {
        "code": 0,
        "data": {
            "configs": [c.to_dict() for c in configs],
            "total": len(configs)
        }
    }


@router.get("/configs/{league_code}")
def get_config(league_code: str, db: Session = Depends(get_db)):
    """获取指定联赛的Elo配置"""
    config = db.query(LeagueEloConfig).filter(
        LeagueEloConfig.league_code == league_code
    ).first()
    
    if not config:
        raise HTTPException(status_code=404, detail=f"联赛 {league_code} 不存在")
    
    return {"code": 0, "data": config.to_dict()}


@router.put("/configs/{league_code}")
def update_config(
    league_code: str,
    k_value: float = Query(None),
    home_advantage: float = Query(None),
    rating_floor: float = Query(None),
    rating_ceiling: float = Query(None),
    db: Session = Depends(get_db)
):
    """更新联赛Elo配置"""
    config = db.query(LeagueEloConfig).filter(
        LeagueEloConfig.league_code == league_code
    ).first()
    
    if not config:
        raise HTTPException(status_code=404, detail=f"联赛 {league_code} 不存在")
    
    if k_value is not None:
        config.k_value = k_value
    if home_advantage is not None:
        config.home_advantage = home_advantage
    if rating_floor is not None:
        config.rating_floor = rating_floor
    if rating_ceiling is not None:
        config.rating_ceiling = rating_ceiling
    
    config.last_updated = datetime.now()
    db.commit()
    
    return {"code": 0, "message": "配置已更新", "data": config.to_dict()}


# ==================== Elo排行榜 ====================

@router.get("/standings/{league_code}")
def get_standings(
    league_code: str,
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """获取联赛Elo排行榜"""
    calculator = IndependentEloCalculator(db, league_code)
    standings = calculator.get_league_standings(limit)
    
    return {
        "code": 0,
        "data": {
            "league_code": league_code,
            "standings": standings,
            "total": len(standings)
        }
    }


# ==================== 球队Elo ====================

@router.get("/teams/{league_code}/{team_name}")
def get_team_elo(league_code: str, team_name: str, db: Session = Depends(get_db)):
    """获取球队Elo信息"""
    calculator = IndependentEloCalculator(db, league_code)
    team_info = calculator.get_team_elo(team_name)
    
    if not team_info:
        raise HTTPException(status_code=404, detail=f"球队 {team_name} 不存在")
    
    return {"code": 0, "data": team_info}


@router.get("/teams/{league_code}/{team_name}/history")
def get_team_elo_history(
    league_code: str,
    team_name: str,
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """获取球队Elo变化历史"""
    updater = EloUpdater(db)
    history = updater.get_team_history(league_code, team_name, limit)
    
    return {
        "code": 0,
        "data": {
            "league_code": league_code,
            "team_name": team_name,
            "history": history,
            "total": len(history)
        }
    }


@router.post("/teams/{league_code}/{team_name}/calculate")
def calculate_team_prob(
    league_code: str,
    team_name: str,
    opponent: str,
    db: Session = Depends(get_db)
):
    """计算球队对阵概率（基于当前Elo）"""
    calculator = IndependentEloCalculator(db, league_code)
    probs = calculator.calculate_elo_prob(team_name, opponent)
    
    return {
        "code": 0,
        "data": {
            "home_team": team_name,
            "away_team": opponent,
            "probabilities": probs
        }
    }


# ==================== 历史初始化 ====================

@router.post("/initialize")
def initialize_all_leagues(db: Session = Depends(get_db)):
    """初始化所有联赛的Elo（从历史数据）"""
    initializer = EloHistoryInitializer(db)
    results = initializer.initialize_all_leagues()
    
    return {
        "code": 0,
        "message": "初始化完成",
        "data": results
    }


@router.post("/initialize/{league_code}")
def initialize_league(
    league_code: str,
    league_name: str = None,
    db: Session = Depends(get_db)
):
    """初始化指定联赛的Elo"""
    # 获取联赛名称
    if not league_name:
        config = db.query(LeagueEloConfig).filter(
            LeagueEloConfig.league_code == league_code
        ).first()
        if config:
            league_name = config.league_name
    
    if not league_name:
        raise HTTPException(status_code=400, detail="需要提供 league_name")
    
    # 构建数据库路径
    from app.services.elo_history_initializer import LEAGUE_CODE_MAP
    import os
    
    # __file__ = backend/app/routers/elo_system.py
    # dirname(__file__) = backend/app/routers
    # dirname(dirname(__file__)) = backend/app
    # dirname(dirname(dirname(__file__))) = backend
    # dirname(dirname(dirname(dirname(__file__)))) = 项目根目录
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
    db_root = os.path.join(project_root, 'database')
    
    # 查找数据库路径
    history_db = None
    for name, code in LEAGUE_CODE_MAP.items():
        if code == league_code:
            db_path = os.path.join(db_root, name, 'history.db')
            if os.path.exists(db_path):
                history_db = db_path
                league_name = name
                break
    
    if not history_db:
        raise HTTPException(status_code=404, detail=f"找不到联赛 {league_code} 的历史数据库")
    
    initializer = EloHistoryInitializer(db)
    result = initializer.initialize_league(league_code, league_name, history_db)
    
    return {"code": 0, "message": "初始化完成", "data": result}


@router.post("/reset/{league_code}")
def reset_league_elo(league_code: str, db: Session = Depends(get_db)):
    """重置指定联赛的Elo数据"""
    initializer = EloHistoryInitializer(db)
    result = initializer.reset_league(league_code)
    
    return {"code": 0, "message": "已重置", "data": result}


# ==================== 实时更新 ====================

@router.post("/update")
def update_elo_from_result(
    league_code: str,
    home_team: str,
    away_team: str,
    home_score: int,
    away_score: int,
    match_id: str = Query(None),
    match_date: datetime = Query(None),
    league_name: str = Query(None),
    db: Session = Depends(get_db)
):
    """从比赛结果更新Elo"""
    updater = EloUpdater(db)
    result = updater.update_from_match_result(
        league_code=league_code,
        home_team=home_team,
        away_team=away_team,
        home_score=home_score,
        away_score=away_score,
        match_id=match_id,
        match_date=match_date,
        league_name=league_name
    )
    
    return {"code": 0, "message": "Elo已更新", "data": result}


@router.post("/rollback/{match_id}")
def rollback_elo_change(
    match_id: str,
    league_code: str,
    db: Session = Depends(get_db)
):
    """回滚比赛的Elo变更"""
    updater = EloUpdater(db)
    result = updater.rollback_match(match_id, league_code)
    
    return {"code": 0, "message": "已回滚", "data": result}


# ==================== 搜索 ====================

@router.get("/search")
def search_teams(
    q: str = Query(..., min_length=1),
    league_code: str = Query(None),
    db: Session = Depends(get_db)
):
    """搜索球队"""
    query = db.query(LeagueElo).filter(
        LeagueElo.team_name.like(f"%{q}%")
    )
    
    if league_code:
        query = query.filter(LeagueElo.league_code == league_code)
    
    teams = query.limit(20).all()
    
    return {
        "code": 0,
        "data": {
            "teams": [t.to_dict() for t in teams],
            "total": len(teams)
        }
    }
