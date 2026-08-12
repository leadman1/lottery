"""
联赛数据中心 - 数据初始化脚本

从现有数据源初始化联赛数据
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models.league_data_models import LeagueSeason, TeamSeasonStats, LeagueStats
from app.models.team_elo_v2 import TeamEloCurrent, LeagueEloConfig

# 数据库路径
DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')
engine = create_engine(f'sqlite:///{DB_PATH}')
SessionLocal = sessionmaker(bind=engine)


# 联赛赛季映射
LEAGUE_SEASONS = {
    "K1": "2026",
    "K2": "2026",
    "EPL": "2026",
    "LALIGA": "2026",
    "SERIEA": "2026",
    "BUNDESLIGA": "2026",
    "BUNDESLIGA2": "2026",
    "LIGUE1": "2026",
    "LIGUE2": "2026",
    "EREDIVISIE": "2026",
    "EREDIVISIE2": "2026",
    "PRIMERA": "2026",
    "SWE": "2026",
    "NOR": "2026",
    "FIN": "2026",
    "SCO": "2026",
    "CHAMPIONSHIP": "2026",
    "EFL": "2026",
    "UCL": "2026",
    "UEL": "2026",
    "BRA": "2026",
    "BRA_CUP": "2026",
    "J1": "2026",
    "J2": "2026",
}


def init_league_seasons():
    """初始化联赛赛季信息"""
    db = SessionLocal()
    try:
        # 获取联赛配置
        configs = db.query(LeagueEloConfig).all()
        
        for config in configs:
            league_code = config.league_code
            season = LEAGUE_SEASONS.get(league_code, "2026")
            
            # 检查是否已存在
            existing = db.query(LeagueSeason).filter(
                LeagueSeason.league_code == league_code,
                LeagueSeason.season == season
            ).first()
            
            if not existing:
                league_season = LeagueSeason(
                    league_code=league_code,
                    league_name=config.league_name,
                    season=season,
                    season_name=f"{season}赛季",
                    team_count=0,  # 稍后更新
                    round_count=34,
                    current_round=1,
                    is_current=1
                )
                db.add(league_season)
                print(f"添加赛季: {league_code} {season}")
            else:
                print(f"赛季已存在: {league_code} {season}")
        
        db.commit()
        print(f"\n联赛赛季初始化完成，共 {db.query(LeagueSeason).count()} 个赛季")
    finally:
        db.close()


def migrate_team_elo_to_stats():
    """从team_elo_current迁移数据到TeamSeasonStats"""
    db = SessionLocal()
    try:
        # 获取所有球队Elo数据
        teams = db.query(TeamEloCurrent).all()
        print(f"找到 {len(teams)} 支球队Elo数据")
        
        added_count = 0
        for team in teams:
            league_code = team.league_code
            season = LEAGUE_SEASONS.get(league_code, "2026")
            
            # 检查是否已存在
            existing = db.query(TeamSeasonStats).filter(
                TeamSeasonStats.league_code == league_code,
                TeamSeasonStats.season == season,
                TeamSeasonStats.team_name == team.team_name
            ).first()
            
            if not existing:
                stats = TeamSeasonStats(
                    league_code=league_code,
                    season=season,
                    team_name=team.team_name,
                    elo_rating=team.elo_rating,
                    elo_initial=team.elo_initial,
                    played=team.match_count,
                    wins=team.win_count,
                    draws=team.draw_count,
                    losses=team.loss_count,
                    goals_for=team.goal_scored or 0,
                    goals_against=team.goal_conceded or 0,
                    # 主客场统计暂时为空
                )
                db.add(stats)
                added_count += 1
        
        db.commit()
        print(f"迁移了 {added_count} 支球队数据")
        
        # 更新联赛赛季的球队数量
        for league_code in set([t.league_code for t in teams]):
            season = LEAGUE_SEASONS.get(league_code, "2026")
            team_count = db.query(TeamSeasonStats).filter(
                TeamSeasonStats.league_code == league_code,
                TeamSeasonStats.season == season
            ).count()
            
            league_season = db.query(LeagueSeason).filter(
                LeagueSeason.league_code == league_code,
                LeagueSeason.season == season
            ).first()
            
            if league_season:
                league_season.team_count = team_count
                print(f"更新 {league_code} 球队数量: {team_count}")
        
        db.commit()
        print(f"\n球队数据迁移完成")
        
    finally:
        db.close()


def init_league_stats():
    """初始化联赛整体统计"""
    db = SessionLocal()
    try:
        # 获取所有联赛赛季
        seasons = db.query(LeagueSeason).all()
        
        for season_info in seasons:
            league_code = season_info.league_code
            season = season_info.season
            
            # 检查是否已存在
            existing = db.query(LeagueStats).filter(
                LeagueStats.league_code == league_code,
                LeagueStats.season == season
            ).first()
            
            if not existing:
                # 获取球队统计数据计算联赛统计
                teams_stats = db.query(TeamSeasonStats).filter(
                    TeamSeasonStats.league_code == league_code,
                    TeamSeasonStats.season == season
                ).all()
                
                total_matches = sum([t.played for t in teams_stats]) // 2  # 每场比赛算两队
                total_goals = sum([(t.goals_for or 0) for t in teams_stats])
                
                # 简单估算胜负平比例（基于Elo系统通常分布）
                home_win_rate = 0.45
                draw_rate = 0.27
                away_win_rate = 0.28
                
                stats = LeagueStats(
                    league_code=league_code,
                    season=season,
                    total_matches=total_matches,
                    total_goals=total_goals,
                    avg_goals=total_goals / total_matches if total_matches > 0 else 0,
                    home_wins=int(total_matches * home_win_rate),
                    draws=int(total_matches * draw_rate),
                    away_wins=int(total_matches * away_win_rate),
                    home_win_rate=home_win_rate * 100,
                    draw_rate=draw_rate * 100,
                    away_win_rate=away_win_rate * 100,
                )
                db.add(stats)
                print(f"添加联赛统计: {league_code} {season}")
        
        db.commit()
        print(f"\n联赛统计初始化完成")
        
    finally:
        db.close()


if __name__ == '__main__':
    print("=" * 50)
    print("联赛数据中心 - 数据初始化")
    print("=" * 50)
    
    print("\n1. 初始化联赛赛季信息...")
    init_league_seasons()
    
    print("\n2. 迁移球队数据...")
    migrate_team_elo_to_stats()
    
    print("\n3. 初始化联赛统计...")
    init_league_stats()
    
    print("\n初始化完成！")
