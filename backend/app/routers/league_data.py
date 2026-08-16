"""
联赛数据中心 - API路由

提供联赛数据查询接口
"""
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc, func, text

from app.database import get_db
from app.models.league_data_models import LeagueSeason, TeamSeasonStats, LeagueMatch, LeagueStats
from app.models.team_elo_v2 import TeamEloCurrent, TeamEloLog, TeamEloRound

router = APIRouter(prefix="/league", tags=["联赛数据中心"])

# 数据源映射: league_code -> 表名
HISTORY_TABLE_MAP = {
    'J1': 'history_j1',
    'J2': 'history_j2',
    'BUNDESLIGA2': 'history_g2',
}


def get_history_table_name(league_code: str) -> str:
    """获取联赛对应的历史数据表名"""
    return HISTORY_TABLE_MAP.get(league_code)


def query_rounds_from_history(db: Session, league_code: str, season: str):
    """从历史表查询轮次信息"""
    table_name = get_history_table_name(league_code)
    if not table_name:
        return []
    
    query = text(f"""
        SELECT round_number, round_name, COUNT(*) as match_count
        FROM {table_name}
        WHERE season = :season
        GROUP BY round_number, round_name
        ORDER BY round_number ASC
    """)
    result = db.execute(query, {"season": season})
    return result.fetchall()


def query_schedule_from_history(db: Session, league_code: str, season: str, round_num: int = None, limit: int = 200):
    """从历史表查询赛程"""
    table_name = get_history_table_name(league_code)
    if not table_name:
        return []
    
    sql = f"""
        SELECT id, season, match_date, round_number, round_name,
               home_team, away_team, home_score, away_score, status,
               match_time
        FROM {table_name}
        WHERE season = :season
    """
    params = {"season": season}
    
    if round_num is not None:
        sql += " AND round_number = :round_num"
        params["round_num"] = round_num
    
    sql += " ORDER BY round_number ASC, match_date ASC LIMIT :limit"
    params["limit"] = limit
    
    result = db.execute(text(sql), params)
    return result.fetchall()


# ==================== 联赛信息 ====================

@router.get("/leagues")
def get_all_leagues(db: Session = Depends(get_db)):
    """获取所有有数据的联赛列表"""
    # 从 league_match 表获取有实际数据的联赛
    leagues = db.execute(
        text("""
            SELECT DISTINCT lm.league_code,
                   COALESCE(ls.league_name, lm.league_code) as league_name
            FROM league_match lm
            LEFT JOIN league_season ls ON ls.league_code = lm.league_code
            ORDER BY lm.league_code
        """)
    ).fetchall()
    
    # 联赛名称映射
    league_names = {
        'K1': 'K联赛',
        'BUNDESLIGA': '德甲',
        'EPL': '英超',
        'SERIEA': '意甲',
        'LALIGA': '西甲',
        'LIGUE1': '法甲',
        'J1': 'J联赛',
    }
    
    return {
        "code": 0,
        "data": {
            "leagues": [
                {
                    "league_code": l[0],
                    "league_name": league_names.get(l[0], l[1] or l[0]),
                    "is_current": True
                }
                for l in leagues
            ]
        }
    }


@router.get("/{code}/seasons")
def get_seasons(code: str, db: Session = Depends(get_db)):
    """获取指定联赛的所有赛季"""
    # 从 league_match 表获取赛季列表
    seasons = db.execute(
        text("""
            SELECT DISTINCT season 
            FROM league_match 
            WHERE league_code = :code
            ORDER BY season DESC
        """),
        {"code": code}
    ).fetchall()
    
    return {
        "code": 0,
        "data": {
            "league_code": code,
            "seasons": [{"season": s[0]} for s in seasons]
        }
    }


@router.get("/{code}/{season}/info")
def get_season_info(code: str, season: str, db: Session = Depends(get_db)):
    """获取赛季基本信息"""
    season_info = db.query(LeagueSeason).filter(
        and_(
            LeagueSeason.league_code == code,
            LeagueSeason.season == season
        )
    ).first()
    
    if not season_info:
        return {
            "code": 404,
            "message": "赛季信息不存在"
        }
    
    return {
        "code": 0,
        "data": season_info.to_dict()
    }


# ==================== 积分榜 ====================

@router.get("/{code}/{season}/standings")
def get_standings(
    code: str, 
    season: str, 
    round_num: int = Query(None, description="轮次，默认为最后一轮"),
    db: Session = Depends(get_db)
):
    """获取赛季积分榜，支持指定轮次，包含Elo数据"""
    
    # 获取轮次信息（优先使用正常轮次，排除附加赛的3500+）
    max_normal_round = db.execute(
        text("""SELECT MAX(round_number) FROM team_season_stats 
           WHERE league_code=:code AND season=:season AND round_number < 1000"""),
        {"code": code, "season": season}
    ).fetchone()[0]
    
    # 获取绝对最大轮次（包括附加赛）
    max_round = db.execute(
        text("""SELECT MAX(round_number) FROM team_season_stats 
           WHERE league_code=:code AND season=:season"""),
        {"code": code, "season": season}
    ).fetchone()[0]
    
    # 确定目标轮次
    if round_num is not None:
        target_round = round_num
    elif max_normal_round:
        target_round = max_normal_round
    else:
        target_round = max_round  # 使用附加赛轮次作为备选
    
    if not target_round:
        return {
            "code": 0,
            "data": {
                "league_code": code,
                "season": season,
                "current_round": None,
                "requested_round": round_num,
                "standings": [],
                "total": 0
            }
        }
    
    # 获取积分榜
    standings = db.query(TeamSeasonStats).filter(
        and_(
            TeamSeasonStats.league_code == code,
            TeamSeasonStats.season == season,
            TeamSeasonStats.round_number == target_round
        )
    ).order_by(
        TeamSeasonStats.points.desc(),
        TeamSeasonStats.goal_diff.desc()
    ).all()
    
    # 如果没有找到数据，尝试使用最大轮次
    if not standings and target_round != max_round:
        standings = db.query(TeamSeasonStats).filter(
            and_(
                TeamSeasonStats.league_code == code,
                TeamSeasonStats.season == season,
                TeamSeasonStats.round_number == max_round
            )
        ).order_by(
            TeamSeasonStats.points.desc(),
            TeamSeasonStats.goal_diff.desc()
        ).all()
        target_round = max_round
    
    # 获取Elo数据（该轮结束后）
    elo_data = {}
    elo_records = db.query(TeamEloRound).filter(
        and_(
            TeamEloRound.league_code == code,
            TeamEloRound.season == season,
            TeamEloRound.round_number == target_round
        )
    ).all()
    for e in elo_records:
        elo_data[e.team_name] = e.elo
    
    # 合并积分榜和Elo数据
    result = []
    for s in standings:
        item = s.to_dict()
        item['elo_rating'] = elo_data.get(s.team_name)
        result.append(item)
    
    return {
        "code": 0,
        "data": {
            "league_code": code,
            "season": season,
            "current_round": max_normal_round or max_round,
            "requested_round": round_num,
            "standings": result,
            "total": len(result)
        }
    }


# ==================== 赛程赛果 ====================

@router.get("/{code}/{season}/schedule")
def get_schedule(
    code: str,
    season: str,
    round_num: int = Query(None, description="轮次"),
    status: str = Query(None, description="状态: scheduled/finished"),
    limit: int = Query(50, ge=1, le=200),
    include_elo: bool = Query(False, description="是否包含Elo数据"),
    db: Session = Depends(get_db)
):
    """获取赛程赛果（可选包含Elo数据）"""
    
    # 检查是否使用历史表
    history_table = get_history_table_name(code)
    
    if history_table:
        # 从历史表获取
        raw_matches = query_schedule_from_history(db, code, season, round_num, limit)
        
        # 转换为字典格式
        matches = []
        for m in raw_matches:
            matches.append(type('Match', (), {
                'id': m.id,
                'season': m.season,
                'match_date': m.match_date,
                'round_number': m.round_number,
                'round_name': m.round_name,
                'home_team': m.home_team,
                'away_team': m.away_team,
                'home_score': m.home_score,
                'away_score': m.away_score,
                'status': m.status,
                'to_dict': lambda self: {
                    'id': str(self.id),
                    'season': self.season,
                    'match_date': str(self.match_date)[:19],
                    'round_number': self.round_number,
                    'round_name': self.round_name,
                    'home_team': self.home_team,
                    'away_team': self.away_team,
                    'home_score': self.home_score,
                    'away_score': self.away_score,
                    'status': self.status,
                }
            })())
    else:
        # 从league_match表获取
        query = db.query(LeagueMatch).filter(
            and_(
                LeagueMatch.league_code == code,
                LeagueMatch.season == season
            )
        )
        
        if round_num is not None:
            query = query.filter(LeagueMatch.round_number == round_num)
        
        if status:
            # 支持多种状态值
            if status == 'finished':
                # finished 表示有比分记录的比赛
                query = query.filter(LeagueMatch.home_score.isnot(None))
            else:
                query = query.filter(LeagueMatch.status == status)
        
        # 添加无结果标记（用于前端判断是否显示积分榜）
        matches = query.order_by(
            LeagueMatch.round_number.asc(),
            LeagueMatch.match_date.asc()
        ).limit(limit).all()
    
    # 如果需要包含Elo数据，从team_elo_round中获取
    elo_data = {}
    if include_elo:
        # 获取该赛季所有轮的Elo快照
        elo_snaps = db.query(TeamEloRound).filter(
            and_(
                TeamEloRound.league_code == code,
                TeamEloRound.season == season
            )
        ).all()
        # 记录每个轮次每个球队的Elo
        for snap in elo_snaps:
            key = (snap.round_number, snap.team_name)
            elo_data[key] = snap.elo
    
    # 获取所有球队名称（用于第1轮初始化）
    all_teams = set()
    for m in matches:
        all_teams.add(m.home_team)
        all_teams.add(m.away_team)
    
    # 构建返回数据
    matches_data = []
    for m in matches:
        match_dict = m.to_dict()
        if include_elo:
            prev_round = m.round_number - 1
            
            # 获取主队Elo
            home_key = (prev_round, m.home_team)
            home_elo = elo_data.get(home_key)
            if home_elo is None and prev_round == 0:
                # 第1轮使用初始Elo 1500
                home_elo = 1500.0
            
            # 获取客队Elo
            away_key = (prev_round, m.away_team)
            away_elo = elo_data.get(away_key)
            if away_elo is None and prev_round == 0:
                # 第1轮使用初始Elo 1500
                away_elo = 1500.0
            
            match_dict["home_elo_before"] = round(home_elo, 1) if home_elo else 1500
            match_dict["away_elo_before"] = round(away_elo, 1) if away_elo else 1500
        matches_data.append(match_dict)
    
    return {
        "code": 0,
        "data": {
            "league_code": code,
            "season": season,
            "matches": matches_data,
            "total": len(matches_data)
        }
    }


@router.get("/{code}/{season}/rounds")
def get_rounds(code: str, season: str, db: Session = Depends(get_db)):
    """获取赛季所有轮次"""
    
    # 检查是否使用历史表
    history_table = get_history_table_name(code)
    if history_table:
        # 从历史表获取
        rounds = query_rounds_from_history(db, code, season)
        rounds_data = [
            {
                "round_number": r.round_number,
                "round_name": r.round_name or f"第{r.round_number}轮",
                "match_count": r.match_count
            }
            for r in rounds
        ]
    else:
        # 从league_match表获取
        rounds = db.query(
            LeagueMatch.round_number,
            LeagueMatch.round_name,
            func.count(LeagueMatch.id).label('match_count')
        ).filter(
            and_(
                LeagueMatch.league_code == code,
                LeagueMatch.season == season
            )
        ).group_by(
            LeagueMatch.round_number,
            LeagueMatch.round_name
        ).order_by(LeagueMatch.round_number.asc()).all()
        
        rounds_data = [
            {
                "round_number": r.round_number,
                "round_name": r.round_name or f"第{r.round_number}轮",
                "match_count": r.match_count
            }
            for r in rounds
        ]
    
    return {
        "code": 0,
        "data": {
            "league_code": code,
            "season": season,
            "rounds": rounds_data
        }
    }


# ==================== 联赛统计 ====================

@router.get("/{code}/{season}/stats")
def get_league_stats(code: str, season: str, db: Session = Depends(get_db)):
    """获取联赛完整统计"""
    # 从数据库实时计算统计
    matches = db.query(LeagueMatch).filter(
        and_(
            LeagueMatch.league_code == code,
            LeagueMatch.season == season,
            LeagueMatch.status == 'finished',
            LeagueMatch.home_score.isnot(None),
            LeagueMatch.away_score.isnot(None)
        )
    ).all()
    
    if not matches:
        return {
            "code": 404,
            "message": "没有比赛数据"
        }
    
    # ========== 基础统计 ==========
    total_matches = len(matches)
    total_goals = sum(m.home_score + m.away_score for m in matches)
    avg_goals = total_goals / total_matches if total_matches > 0 else 0
    
    # ========== 胜平负统计 ==========
    home_wins = sum(1 for m in matches if m.home_score > m.away_score)
    draws = sum(1 for m in matches if m.home_score == m.away_score)
    away_wins = sum(1 for m in matches if m.home_score < m.away_score)
    
    home_win_rate = home_wins / total_matches * 100 if total_matches > 0 else 0
    draw_rate = draws / total_matches * 100 if total_matches > 0 else 0
    away_win_rate = away_wins / total_matches * 100 if total_matches > 0 else 0
    
    # ========== 主客场统计 ==========
    home_stats = {
        'wins': home_wins,
        'goals': sum(m.home_score for m in matches),
        'avg_goals': sum(m.home_score for m in matches) / total_matches if total_matches > 0 else 0
    }
    away_stats = {
        'wins': away_wins,
        'goals': sum(m.away_score for m in matches),
        'avg_goals': sum(m.away_score for m in matches) / total_matches if total_matches > 0 else 0
    }
    
    # ========== 进球分布统计 ==========
    goal_distribution = {}
    for m in matches:
        total = m.home_score + m.away_score
        if total not in goal_distribution:
            goal_distribution[total] = 0
        goal_distribution[total] += 1
    
    # ========== 按轮次类型统计 ==========
    from app.standards import get_round_type
    
    regular_matches = []
    playoff_matches = []
    for m in matches:
        round_type = get_round_type(m.round_number or 0)
        if round_type == 'regular':
            regular_matches.append(m)
        else:
            playoff_matches.append(m)
    
    # ========== Elo统计 ==========
    elo_data = db.query(TeamEloRound).filter(
        and_(
            TeamEloRound.league_code == code,
            TeamEloRound.season == season
        )
    ).all()
    
    if elo_data:
        elo_values = [e.elo for e in elo_data]
        avg_elo = sum(elo_values) / len(elo_values) if elo_values else 1500
        max_elo = max(elo_values) if elo_values else 1500
        min_elo = min(elo_values) if elo_values else 1500
        
        # Elo最高和最低的球队
        elo_by_team = {}
        for e in elo_data:
            if e.team_name not in elo_by_team or e.round_number > elo_by_team[e.team_name]['round']:
                elo_by_team[e.team_name] = {'elo': e.elo, 'round': e.round_number}
        
        top_elo_teams = sorted(elo_by_team.items(), key=lambda x: x[1]['elo'], reverse=True)[:5]
        bottom_elo_teams = sorted(elo_by_team.items(), key=lambda x: x[1]['elo'])[:5]
    else:
        avg_elo = max_elo = min_elo = 1500
        top_elo_teams = []
        bottom_elo_teams = []
    
    # ========== 积分榜统计 ==========
    final_standings = db.query(TeamSeasonStats).filter(
        and_(
            TeamSeasonStats.league_code == code,
            TeamSeasonStats.season == season
        )
    ).order_by(TeamSeasonStats.round_number.desc()).all()
    
    if final_standings:
        # 获取最后一轮的积分榜
        last_round = final_standings[0].round_number
        last_round_standings = [s for s in final_standings if s.round_number == last_round]
        
        # 冠军和降级区
        sorted_by_points = sorted(last_round_standings, key=lambda x: x.points, reverse=True)
        champion = sorted_by_points[0] if sorted_by_points else None
        
        # 进球最多和最少
        top_scorer = max(last_round_standings, key=lambda x: x.goals_for) if last_round_standings else None
        least_conceded = min(last_round_standings, key=lambda x: x.goals_against) if last_round_standings else None
    else:
        champion = top_scorer = least_conceded = None
    
    return {
        "code": 0,
        "data": {
            # 基础统计
            "basic": {
                "total_matches": total_matches,
                "total_goals": total_goals,
                "avg_goals": round(avg_goals, 2),
            },
            # 胜平负统计
            "result_stats": {
                "home_wins": home_wins,
                "draws": draws,
                "away_wins": away_wins,
                "home_win_rate": round(home_win_rate, 1),
                "draw_rate": round(draw_rate, 1),
                "away_win_rate": round(away_win_rate, 1),
            },
            # 大小球统计 (大2.5球 = 总进球>=3)
            "over_under_stats": {
                "over_25_rate": round(sum(1 for m in matches if (m.home_score + m.away_score) >= 3) / total_matches * 100, 1) if total_matches > 0 else 0,
                "under_25_rate": round(sum(1 for m in matches if (m.home_score + m.away_score) <= 2) / total_matches * 100, 1) if total_matches > 0 else 0,
            },
            # 主客场统计
            "home_away_stats": {
                "home": home_stats,
                "away": away_stats,
            },
            # 进球分布
            "goal_distribution": dict(sorted(goal_distribution.items())),
            # 常规赛 vs 季后赛
            "round_type_stats": {
                "regular": {
                    "matches": len(regular_matches),
                    "home_wins": sum(1 for m in regular_matches if m.home_score > m.away_score),
                    "draws": sum(1 for m in regular_matches if m.home_score == m.away_score),
                    "away_wins": sum(1 for m in regular_matches if m.home_score < m.away_score),
                    "avg_goals": round(sum(m.home_score + m.away_score for m in regular_matches) / len(regular_matches), 2) if regular_matches else 0,
                },
                "playoff": {
                    "matches": len(playoff_matches),
                    "home_wins": sum(1 for m in playoff_matches if m.home_score > m.away_score),
                    "draws": sum(1 for m in playoff_matches if m.home_score == m.away_score),
                    "away_wins": sum(1 for m in playoff_matches if m.home_score < m.away_score),
                    "avg_goals": round(sum(m.home_score + m.away_score for m in playoff_matches) / len(playoff_matches), 2) if playoff_matches else 0,
                },
            },
            # Elo统计
            "elo_stats": {
                "avg_elo": round(avg_elo, 1),
                "max_elo": round(max_elo, 1),
                "min_elo": round(min_elo, 1),
                "top_teams": [
                    {"team": team, "elo": round(data['elo'], 1)} 
                    for team, data in top_elo_teams
                ],
                "bottom_teams": [
                    {"team": team, "elo": round(data['elo'], 1)} 
                    for team, data in bottom_elo_teams
                ],
            },
            # 积分榜统计
            "standings_stats": {
                "champion": {
                    "team": champion.team_name if champion else None,
                    "points": champion.points if champion else 0,
                } if champion else None,
                "top_scorer": {
                    "team": top_scorer.team_name if top_scorer else None,
                    "goals": top_scorer.goals_for if top_scorer else 0,
                } if top_scorer else None,
                "best_defense": {
                    "team": least_conceded.team_name if least_conceded else None,
                    "goals_against": least_conceded.goals_against if least_conceded else 0,
                } if least_conceded else None,
            },
        }
    }


# ==================== 球队详情 ====================

@router.get("/{code}/{season}/teams")
def get_teams(code: str, season: str, db: Session = Depends(get_db)):
    """获取赛季参赛球队列表"""
    teams = db.query(TeamSeasonStats).filter(
        and_(
            TeamSeasonStats.league_code == code,
            TeamSeasonStats.season == season
        )
    ).order_by(TeamSeasonStats.position.asc()).all()
    
    return {
        "code": 0,
        "data": {
            "league_code": code,
            "season": season,
            "teams": [
                {
                    "team_name": t.team_name,
                    "position": t.position,
                    "points": t.points,
                    "elo_rating": t.elo_rating
                }
                for t in teams
            ],
            "total": len(teams)
        }
    }


@router.get("/{code}/{season}/team/{team_name}")
def get_team_detail(
    code: str,
    season: str,
    team_name: str,
    db: Session = Depends(get_db)
):
    """获取球队详细数据"""
    team = db.query(TeamSeasonStats).filter(
        and_(
            TeamSeasonStats.league_code == code,
            TeamSeasonStats.season == season,
            TeamSeasonStats.team_name == team_name
        )
    ).first()
    
    if not team:
        return {
            "code": 404,
            "message": "球队不存在"
        }
    
    # 获取球队Elo历史
    elo_logs = db.query(TeamEloLog).filter(
        and_(
            TeamEloLog.league_code == code,
            TeamEloLog.team_name == team_name
        )
    ).order_by(TeamEloLog.match_date.desc()).limit(20).all()
    
    return {
        "code": 0,
        "data": {
            "team": team.to_dict(),
            "elo_history": [
                {
                    "match_date": log.match_date.isoformat() if log.match_date else None,
                    "elo_before": log.elo_before,
                    "elo_after": log.elo_after,
                    "elo_change": log.elo_change,
                    "opponent": log.opponent,
                    "result": log.actual_result
                }
                for log in elo_logs
            ]
        }
    }


# ==================== Elo动态 ====================

@router.get("/{code}/elo/ranking")
def get_elo_ranking(
    code: str,
    season: str = Query(None, description="赛季，不传则获取当前Elo"),
    limit: int = Query(20, ge=1, le=50),
    db: Session = Depends(get_db)
):
    """获取联赛Elo排行榜"""
    
    # 如果没有指定赛季，使用该联赛的最新赛季
    if not season:
        latest_season = db.execute(
            text("""
                SELECT MAX(season) FROM league_match WHERE league_code=:code
            """),
            {"code": code}
        ).fetchone()
        if latest_season:
            season = latest_season[0]
    
    if season:
        # 获取每支球队最后一场比赛后的Elo
        elo_data = db.execute(
            text("""
                SELECT team_name, elo, played, wins FROM (
                    SELECT ter1.team_name, ter1.elo,
                           COALESCE(tss.played, 0) as played,
                           COALESCE(tss.wins, 0) as wins,
                           ROW_NUMBER() OVER (PARTITION BY ter1.team_name ORDER BY ter1.match_date DESC) as rn
                    FROM team_elo_round ter1
                    LEFT JOIN team_season_stats tss ON tss.league_code=ter1.league_code 
                        AND tss.season=ter1.season 
                        AND tss.team_name=ter1.team_name
                        AND tss.round_number = (
                            SELECT MAX(round_number) FROM team_season_stats 
                            WHERE league_code=ter1.league_code AND season=ter1.season
                        )
                    WHERE ter1.league_code=:code AND ter1.season=:season
                )
                WHERE rn = 1
                ORDER BY elo DESC
                LIMIT :limit
            """),
            {"code": code, "season": season, "limit": limit}
        ).fetchall()
        
        return {
            "code": 0,
            "data": {
                "league_code": code,
                "season": season,
                "rankings": [
                    {
                        "rank": i + 1,
                        "team_name": row[0],
                        "elo_rating": round(float(row[1]), 1),
                        "match_count": int(row[2]) if row[2] else 0,
                        "win_rate": round(row[3] / row[2] * 100, 1) if row[2] and row[2] > 0 else 0,
                    }
                    for i, row in enumerate(elo_data)
                ]
            }
        }
    
    # 如果仍然没有数据，返回空
    return {
        "code": 0,
        "data": {
            "league_code": code,
            "season": season,
            "rankings": []
        }
    }


@router.get("/{code}/elo/history/{team_name}")
def get_team_elo_history(
    code: str,
    team_name: str,
    limit: int = Query(30, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """获取球队Elo历史变化"""
    logs = db.query(TeamEloLog).filter(
        and_(
            TeamEloLog.league_code == code,
            TeamEloLog.team_name == team_name
        )
    ).order_by(TeamEloLog.match_date.asc()).limit(limit).all()
    
    return {
        "code": 0,
        "data": {
            "league_code": code,
            "team_name": team_name,
            "history": [
                {
                    "match_date": log.match_date.isoformat() if log.match_date else None,
                    "round": log.round_number,
                    "elo_before": log.elo_before,
                    "elo_after": log.elo_after,
                    "elo_change": log.elo_change,
                    "opponent": log.opponent,
                    "is_home": bool(log.is_home),
                    "home_score": log.home_score,
                    "away_score": log.away_score,
                    "actual_result": log.actual_result,
                    "expected_result": log.expected_result
                }
                for log in logs
            ]
        }
    }


@router.get("/{code}/elo/round/{round_num}")
def get_round_elo_snapshot(
    code: str,
    round_num: int,
    db: Session = Depends(get_db)
):
    """获取指定轮次Elo快照"""
    snapshots = db.query(TeamEloRound).filter(
        and_(
            TeamEloRound.league_code == code,
            TeamEloRound.round_number == round_num
        )
    ).order_by(TeamEloRound.elo_after.desc()).all()
    
    return {
        "code": 0,
        "data": {
            "league_code": code,
            "round": round_num,
            "teams": [
                {
                    "team_name": s.team_name,
                    "elo_before": s.elo_before,
                    "elo_after": s.elo_after,
                    "elo_change": s.elo_change,
                    "result": s.match_result
                }
                for s in snapshots
            ]
        }
    }


@router.get("/{code}/elo/trend")
def get_elo_trend(
    code: str,
    teams: str = Query(None, description="球队名称，逗号分隔"),
    db: Session = Depends(get_db)
):
    """获取Elo变化趋势（用于图表）"""
    team_list = teams.split(",") if teams else []
    
    if not team_list:
        # 默认返回前5名
        top_teams = db.query(TeamEloCurrent).filter(
            TeamEloCurrent.league_code == code
        ).order_by(TeamEloCurrent.elo_rating.desc()).limit(5).all()
        team_list = [t.team_name for t in top_teams]
    
    trend_data = {}
    for team in team_list:
        logs = db.query(TeamEloLog).filter(
            and_(
                TeamEloLog.league_code == code,
                TeamEloLog.team_name == team
            )
        ).order_by(TeamEloLog.match_date.asc()).all()
        
        if logs:
            trend_data[team] = [
                {
                    "date": log.match_date.strftime("%Y-%m-%d") if log.match_date else None,
                    "round": log.round_number,
                    "elo": log.elo_after
                }
                for log in logs
            ]
    
    return {
        "code": 0,
        "data": {
            "league_code": code,
            "teams": trend_data
        }
    }


# ==================== 比赛详情 ====================

@router.get("/match/{match_id}")
def get_match_detail(match_id: str, db: Session = Depends(get_db)):
    """获取比赛详情"""
    match = db.query(LeagueMatch).filter(
        LeagueMatch.match_id == match_id
    ).first()
    
    if not match:
        return {
            "code": 404,
            "message": "比赛不存在"
        }
    
    return {
        "code": 0,
        "data": match.to_dict()
    }


@router.get("/team/{code}/{team_name}/history")
def get_team_elo_history_simple(
    code: str,
    team_name: str,
    limit: int = Query(20, ge=1, le=50),
    db: Session = Depends(get_db)
):
    """获取球队Elo历史（简化版）"""
    elo_logs = db.query(TeamEloLog).filter(
        and_(
            TeamEloLog.league_code == code,
            TeamEloLog.team_name == team_name
        )
    ).order_by(TeamEloLog.match_date.desc()).limit(limit).all()
    
    return {
        "code": 0,
        "data": {
            "team_name": team_name,
            "history": [
                {
                    "match_date": log.match_date.strftime("%Y-%m-%d") if log.match_date else None,
                    "elo_before": log.elo_before,
                    "elo_after": log.elo_after,
                    "elo_change": log.elo_change,
                    "opponent": log.opponent,
                    "is_home": bool(log.is_home),
                    "home_score": log.home_score,
                    "away_score": log.away_score,
                    "actual_result": log.actual_result,
                }
                for log in elo_logs
            ]
        }
    }


@router.get("/{code}/elo/season/{season}")
def get_season_elo_rounds(
    code: str,
    season: str,
    db: Session = Depends(get_db)
):
    """获取指定赛季的Elo快照（按轮次）"""
    # 获取该赛季所有Elo快照
    snapshots = db.query(TeamEloRound).filter(
        and_(
            TeamEloRound.league_code == code,
            TeamEloRound.season == season
        )
    ).order_by(TeamEloRound.round_number.asc(), TeamEloRound.match_date.asc()).all()
    
    # 按轮次分组
    rounds_data = {}
    for s in snapshots:
        round_key = s.round_number
        if round_key not in rounds_data:
            rounds_data[round_key] = {
                "round_number": round_key,
                "round_name": s.round_name or f"第{round_key}轮",
                "match_date": str(s.match_date)[:10] if s.match_date else None,
                "teams": []
            }
        rounds_data[round_key]["teams"].append({
            "team_name": s.team_name,
            "elo": round(s.elo, 1)
        })
    
    # 转换为排序后的列表
    rounds_list = [
        rounds_data[k] for k in sorted(rounds_data.keys())
    ]
    
    return {
        "code": 0,
        "data": {
            "league_code": code,
            "season": season,
            "total_rounds": len(rounds_list),
            "rounds": rounds_list
        }
    }


@router.get("/{code}/elo/{season}/team/{team_name}")
def get_team_season_elo(
    code: str,
    season: str,
    team_name: str,
    db: Session = Depends(get_db)
):
    """获取球队在指定赛季的Elo变化"""
    snapshots = db.query(TeamEloRound).filter(
        and_(
            TeamEloRound.league_code == code,
            TeamEloRound.season == season,
            TeamEloRound.team_name == team_name
        )
    ).order_by(TeamEloRound.match_date.asc()).all()
    
    return {
        "code": 0,
        "data": {
            "league_code": code,
            "season": season,
            "team_name": team_name,
            "elo_history": [
                {
                    "date": str(s.match_date)[:10] if s.match_date else None,
                    "round_name": s.round_name,
                    "elo": round(s.elo, 1)
                }
                for s in snapshots
            ]
        }
    }
