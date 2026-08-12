"""
初始化独立Elo系统 v2.0 数据

从旧系统(league_elo表)迁移球队数据到v2系统
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models.team_elo_v2 import TeamEloCurrent, TeamEloRound, TeamEloLog, LeagueEloConfig
from app.models.league_elo import LeagueElo
from app.services.team_elo_service import LEAGUE_CODE_MAP, LEAGUE_HOME_ADVANTAGE, LEAGUE_K_VALUE

# 数据库路径
DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')
engine = create_engine(f'sqlite:///{DB_PATH}')
SessionLocal = sessionmaker(bind=engine)


def init_configs():
    """初始化联赛配置"""
    db = SessionLocal()
    try:
        for league_name, league_code in LEAGUE_CODE_MAP.items():
            # 检查是否已存在
            config = db.query(LeagueEloConfig).filter(LeagueEloConfig.league_code == league_code).first()
            if not config:
                config = LeagueEloConfig(
                    league_code=league_code,
                    league_name=league_name,
                    initial_elo=1500.0,
                    k_value=LEAGUE_K_VALUE.get(league_code, 32.0),
                    home_advantage=LEAGUE_HOME_ADVANTAGE.get(league_code, 65.0),
                    rating_floor=1000.0,
                    rating_ceiling=2000.0,
                    is_initialized=1
                )
                db.add(config)
                print(f"添加联赛配置: {league_code}")
            else:
                print(f"联赛配置已存在: {league_code}")
        db.commit()
        print(f"\n联赛配置初始化完成，共 {db.query(LeagueEloConfig).count()} 个联赛")
    finally:
        db.close()


def migrate_teams_from_old_system():
    """从旧系统(league_elo表)迁移球队数据到v2系统"""
    db = SessionLocal()
    try:
        # 获取所有旧系统球队数据
        old_teams = db.query(LeagueElo).all()
        print(f"旧系统球队数据: {len(old_teams)} 条")

        added_count = 0
        for old_team in old_teams:
            # 检查是否已存在
            existing = db.query(TeamEloCurrent).filter(
                TeamEloCurrent.league_code == old_team.league_code,
                TeamEloCurrent.team_name == old_team.team_name
            ).first()

            if not existing:
                new_team = TeamEloCurrent(
                    team_name=old_team.team_name,
                    team_name_en=old_team.team_name_en,
                    league_code=old_team.league_code,
                    league_name=old_team.league_name,
                    elo_rating=old_team.elo_rating,
                    elo_initial=old_team.elo_initial or 1500.0,
                    k_value=old_team.k_value or 32.0,
                    home_advantage=old_team.home_advantage or 65.0,
                    match_count=old_team.match_count or 0,
                    win_count=old_team.win_count or 0,
                    draw_count=old_team.draw_count or 0,
                    loss_count=old_team.loss_count or 0,
                    home_match_count=old_team.home_match_count or 0,
                    home_win_count=old_team.home_win_count or 0
                )
                db.add(new_team)
                added_count += 1

        db.commit()
        print(f"从旧系统迁移: {added_count} 支球队")

        # 统计
        total_teams = db.query(TeamEloCurrent).count()
        print(f"v2系统球队总数: {total_teams}")

    finally:
        db.close()


if __name__ == '__main__':
    print("=" * 50)
    print("独立Elo系统 v2.0 初始化")
    print("=" * 50)

    print("\n1. 初始化联赛配置...")
    init_configs()

    print("\n2. 从旧系统迁移球队数据...")
    migrate_teams_from_old_system()

    print("\n初始化完成！")
