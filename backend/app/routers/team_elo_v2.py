"""
独立Elo评分系统 v2.0 - API路由

新架构：
1. /api/v2/elo/... - 新版Elo接口
"""
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.team_elo_v2 import TeamEloCurrent, TeamEloRound, TeamEloLog, LeagueEloConfig, TeamEloSeasonTransition
from app.services.team_elo_service import TeamEloService
from app.services.round_snapshot import RoundSnapshotManager, RoundProcessor

router = APIRouter(prefix="/v2/elo", tags=["球队Elo v2"])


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


# ==================== 当前Elo排行榜 ====================

@router.get("/standings/{league_code}")
def get_standings(
    league_code: str,
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """获取联赛Elo排行榜（当前数据）"""
    service = TeamEloService(db, league_code)
    standings = service.get_standings(limit)
    
    return {
        "code": 0,
        "data": {
            "league_code": league_code,
            "standings": standings,
            "total": len(standings)
        }
    }


# ==================== Elo历史走势 ====================

@router.get("/history/{league_code}")
def get_league_elo_history(
    league_code: str,
    season: str = Query(None),
    limit_rounds: int = Query(20, ge=1, le=50),
    db: Session = Depends(get_db)
):
    """获取联赛Elo历史走势"""
    recent_rounds = db.query(TeamEloRound.round_number).filter(
        TeamEloRound.league_code == league_code
    ).distinct().order_by(
        TeamEloRound.round_number.desc()
    ).limit(limit_rounds).all()
    
    round_numbers = [r[0] for r in recent_rounds][::-1]
    
    elo_history = []
    for rnd in round_numbers:
        round_records = db.query(TeamEloRound).filter(
            TeamEloRound.league_code == league_code,
            TeamEloRound.round_number == rnd
        ).all()
        
        if round_records:
            elos = [r.elo for r in round_records]
            elo_history.append({
                "round": rnd,
                "avg_elo": round(sum(elos) / len(elos), 1),
                "max_elo": round(max(elos), 1),
                "min_elo": round(min(elos), 1),
                "teams_count": len(elos)
            })
    
    return {
        "code": 0,
        "data": {
            "league_code": league_code,
            "season": season,
            "history": elo_history,
            "total": len(elo_history)
        }
    }


# ==================== 球队Elo对比 ====================

@router.get("/compare/{league_code}")
def compare_teams_elo(
    league_code: str,
    teams: str = Query(..., description="球队名称，用逗号分隔"),
    db: Session = Depends(get_db)
):
    """对比多支球队的Elo"""
    team_list = [t.strip() for t in teams.split(',')]
    
    result = []
    for team_name in team_list:
        team = db.query(TeamEloCurrent).filter(
            TeamEloCurrent.league_code == league_code,
            TeamEloCurrent.team_name == team_name
        ).first()
        
        if team:
            result.append({
                "team_name": team_name,
                "elo": round(team.elo_rating, 1),
                "elo_level": _get_elo_level(team.elo_rating),
                "match_count": team.match_count,
                "win_rate": round(team.win_count / team.match_count, 3) if team.match_count > 0 else 0,
            })
    
    result.sort(key=lambda x: x["elo"], reverse=True)
    
    return {
        "code": 0,
        "data": {
            "league_code": league_code,
            "teams": result,
            "total": len(result)
        }
    }


# ==================== 赛季过渡记录 ====================

@router.get("/transitions/{league_code}")
def get_season_transitions(
    league_code: str,
    db: Session = Depends(get_db)
):
    """获取联赛的赛季过渡记录"""
    transitions = db.query(TeamEloSeasonTransition).filter(
        TeamEloSeasonTransition.league_code == league_code
    ).order_by(
        TeamEloSeasonTransition.to_season,
        TeamEloSeasonTransition.adjustment_reason
    ).all()
    
    return {
        "code": 0,
        "data": {
            "league_code": league_code,
            "transitions": [t.to_dict() for t in transitions],
            "total": len(transitions)
        }
    }


@router.get("/transitions/{league_code}/{team_name}")
def get_team_transitions(
    league_code: str,
    team_name: str,
    db: Session = Depends(get_db)
):
    """获取特定球队的赛季过渡历史"""
    transitions = db.query(TeamEloSeasonTransition).filter(
        TeamEloSeasonTransition.league_code == league_code,
        TeamEloSeasonTransition.team_name == team_name
    ).order_by(TeamEloSeasonTransition.to_season).all()
    
    return {
        "code": 0,
        "data": {
            "league_code": league_code,
            "team_name": team_name,
            "transitions": [t.to_dict() for t in transitions],
            "total": len(transitions)
        }
    }


def _get_elo_level(elo: float) -> str:
    if elo >= 1700:
        return '顶级强队'
    elif elo >= 1600:
        return '强队'
    elif elo >= 1500:
        return '中上'
    elif elo >= 1400:
        return '中游'
    elif elo >= 1300:
        return '中下'
    else:
        return '弱旅'


# ==================== 球队Elo ====================

@router.get("/teams/{league_code}/{team_name}")
def get_team_elo(league_code: str, team_name: str, db: Session = Depends(get_db)):
    """获取球队Elo信息"""
    service = TeamEloService(db, league_code)
    team_info = service.get_team_elo(team_name)
    
    if not team_info:
        raise HTTPException(status_code=404, detail=f"球队 {team_name} 不存在")
    
    # 获取动态数据
    dynamic_stats = service.get_dynamic_stats(team_name)
    
    return {"code": 0, "data": {**team_info, "dynamic": dynamic_stats}}


@router.get("/teams/{league_code}/{team_name}/history")
def get_team_elo_history(
    league_code: str,
    team_name: str,
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """获取球队Elo变化历史"""
    service = TeamEloService(db, league_code)
    history = service.get_team_history(team_name, limit)
    
    return {
        "code": 0,
        "data": {
            "league_code": league_code,
            "team_name": team_name,
            "history": history,
            "total": len(history)
        }
    }


@router.get("/teams/{league_code}/{team_name}/dynamic")
def get_team_dynamic(
    league_code: str,
    team_name: str,
    recent_rounds: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db)
):
    """获取球队动态数据（近N轮表现）"""
    service = TeamEloService(db, league_code)
    dynamic = service.get_dynamic_stats(team_name, recent_rounds)
    
    return {"code": 0, "data": dynamic}


@router.get("/teams/{league_code}/{team_name}/trend")
def get_team_trend(
    league_code: str,
    team_name: str,
    from_round: int = Query(None),
    to_round: int = Query(None),
    db: Session = Depends(get_db)
):
    """获取球队Elo变化趋势"""
    snapshot_manager = RoundSnapshotManager(db, league_code)
    trend = snapshot_manager.get_elo_trend(team_name, from_round, to_round)
    
    return {
        "code": 0,
        "data": {
            "league_code": league_code,
            "team_name": team_name,
            "trend": trend,
            "total": len(trend)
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
    service = TeamEloService(db, league_code)
    probs = service.calculate_elo_prob(team_name, opponent)
    
    return {
        "code": 0,
        "data": {
            "home_team": team_name,
            "away_team": opponent,
            "probabilities": probs
        }
    }


# ==================== 轮次快照 ====================

@router.get("/rounds/{league_code}")
def get_rounds_list(
    league_code: str,
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    """获取轮次列表"""
    rounds = db.query(TeamEloRound).filter(
        TeamEloRound.league_code == league_code
    ).distinct(
        TeamEloRound.round_number
    ).order_by(
        TeamEloRound.round_number.desc()
    ).limit(limit).all()
    
    # 提取轮次信息
    round_list = []
    seen = set()
    for r in rounds:
        if r.round_number not in seen:
            round_list.append({
                "round_number": r.round_number,
                "round_name": r.round_name,
                "match_date": r.match_date.isoformat() if r.match_date else None,
            })
            seen.add(r.round_number)
    
    return {
        "code": 0,
        "data": {
            "league_code": league_code,
            "rounds": round_list,
            "total": len(round_list)
        }
    }


@router.get("/rounds/{league_code}/{round_number}")
def get_round_snapshot(
    league_code: str,
    round_number: int,
    db: Session = Depends(get_db)
):
    """获取指定轮次的Elo快照"""
    snapshot_manager = RoundSnapshotManager(db, league_code)
    snapshot = snapshot_manager.get_round_snapshot(round_number)
    
    return {
        "code": 0,
        "data": {
            "league_code": league_code,
            "round_number": round_number,
            "snapshot": snapshot,
            "total": len(snapshot)
        }
    }


@router.get("/rounds/{league_code}/compare")
def compare_rounds(
    league_code: str,
    round_a: int = Query(..., description="轮次A"),
    round_b: int = Query(..., description="轮次B"),
    db: Session = Depends(get_db)
):
    """对比两个轮次的Elo变化"""
    snapshot_manager = RoundSnapshotManager(db, league_code)
    comparison = snapshot_manager.get_round_comparison(round_a, round_b)
    
    return {
        "code": 0,
        "data": {
            "league_code": league_code,
            "round_a": round_a,
            "round_b": round_b,
            "comparison": comparison,
            "total": len(comparison)
        }
    }


# ==================== 比赛处理 ====================

@router.post("/match")
def process_match(
    league_code: str,
    home_team: str,
    away_team: str,
    home_score: int,
    away_score: int,
    match_id: str = Query(None),
    match_date: datetime = Query(None),
    round_number: int = Query(None),
    db: Session = Depends(get_db)
):
    """处理比赛结果并更新Elo"""
    processor = RoundProcessor(db)
    result = processor.process_match(
        league_code=league_code,
        home_team=home_team,
        away_team=away_team,
        home_score=home_score,
        away_score=away_score,
        match_id=match_id,
        match_date=match_date,
        round_number=round_number,
    )
    
    return {"code": 0, "message": "Elo已更新", "data": result}


@router.post("/rounds/{league_code}/{round_number}/finalize")
def finalize_round(
    league_code: str,
    round_number: int,
    match_date: datetime = Query(None),
    db: Session = Depends(get_db)
):
    """完成一轮比赛，保存Elo快照"""
    processor = RoundProcessor(db)
    result = processor.finalize_round(league_code, round_number, match_date)
    
    return {"code": 0, "message": "轮次已保存", "data": result}


@router.post("/rounds/{league_code}/{round_number}/start")
def start_new_round(
    league_code: str,
    round_number: int,
    db: Session = Depends(get_db)
):
    """开始新轮次"""
    processor = RoundProcessor(db)
    result = processor.start_new_round(league_code, round_number)
    
    return {"code": 0, "message": "新轮次已创建", "data": result}


# ==================== 搜索 ====================

@router.get("/search")
def search_teams(
    q: str = Query(..., min_length=1),
    league_code: str = Query(None),
    db: Session = Depends(get_db)
):
    """搜索球队"""
    query = db.query(TeamEloCurrent).filter(
        TeamEloCurrent.team_name.like(f"%{q}%")
    )
    
    if league_code:
        query = query.filter(TeamEloCurrent.league_code == league_code)
    
    teams = query.limit(20).all()
    
    return {
        "code": 0,
        "data": {
            "teams": [t.to_dict() for t in teams],
            "total": len(teams)
        }
    }


# ==================== 批量初始化 ====================

@router.post("/initialize/{league_code}")
def initialize_league(
    league_code: str,
    league_name: str = Query(None),
    db: Session = Depends(get_db)
):
    """从历史数据初始化联赛Elo"""
    import os
    import sqlite3
    from app.services.team_elo_service import TeamEloService, LEAGUE_CODE_MAP, LEAGUE_HOME_ADVANTAGE
    
    # 确定联赛名称
    if not league_name:
        for name, code in LEAGUE_CODE_MAP.items():
            if code == league_code:
                league_name = name
                break
    
    if not league_name:
        raise HTTPException(status_code=400, detail="无法确定联赛名称")
    
    # 查找数据库
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
    db_root = os.path.join(project_root, 'database')
    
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
    
    # 读取比赛数据
    conn = sqlite3.connect(history_db)
    cursor = conn.cursor()
    
    try:
        # 获取表结构
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [t[0] for t in cursor.fetchall()]
        
        table_name = 'matches' if 'matches' in tables else ('历史总表' if '历史总表' in tables else None)
        
        if not table_name:
            raise HTTPException(status_code=400, detail="找不到数据表")
        
        # 获取列名
        cursor.execute(f"PRAGMA table_info({table_name})")
        all_cols = cursor.fetchall()
        col_names = {c[1] for c in all_cols}
        
        # 查找列
        home_col = next((c for c in ['home_team', '主队', 'home'] if c in col_names), None)
        away_col = next((c for c in ['away_team', '客队', 'away'] if c in col_names), None)
        score_home_col = next((c for c in ['score_home', '主队得分', 'home_score'] if c in col_names), None)
        score_away_col = next((c for c in ['score_away', '客队得分', 'away_score'] if c in col_names), None)
        date_col = next((c for c in ['match_date', '比赛日期', 'date'] if c in col_names), None)
        
        if not all([home_col, away_col, score_home_col, score_away_col]):
            raise HTTPException(status_code=400, detail="找不到必要的列")
        
        # 读取数据
        select_cols = [home_col, away_col, score_home_col, score_away_col]
        if date_col:
            select_cols.append(date_col)
        
        cursor.execute(f"SELECT {','.join(select_cols)} FROM {table_name}")
        rows = cursor.fetchall()
        
    finally:
        conn.close()
    
    # 创建服务
    service = TeamEloService(db, league_code, league_name)
    
    # 处理每场比赛
    processed = 0
    for row in rows:
        if row[2] is not None and row[3] is not None:
            match_date = None
            if len(row) > 4 and row[4]:
                try:
                    match_date = datetime.strptime(str(row[4]), '%Y-%m-%d')
                except:
                    match_date = datetime.now()
            
            try:
                service.update_elo_from_result(
                    home_team_name=row[0],
                    away_team_name=row[1],
                    home_score=row[2],
                    away_score=row[3],
                    match_date=match_date,
                )
                processed += 1
            except Exception as e:
                print(f"处理失败: {row[0]} vs {row[1]}: {e}")
    
    service.commit()
    
    return {
        "code": 0,
        "message": "初始化完成",
        "data": {
            "league_code": league_code,
            "processed": processed,
        }
    }
