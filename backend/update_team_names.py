"""
K联赛球队中文名称标准映射
"""
import sqlite3
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models.team_elo_v2 import TeamEloLog, TeamEloCurrent
from app.models.league_data_models import LeagueMatch

# K联赛球队中文名称标准映射
TEAM_NAME_MAP = {
    # 标准名称
    "Ulsan Hyundai": "蔚山现代",
    "Jeonbuk Hyundai": "全北现代",
    "FC Seoul": "FC首尔",
    "Pohang Steelers": "浦项制铁",
    "Suwon Bluewings": "水原三星蓝翼",
    "Daegu FC": "大邱FC",
    "Incheon United": "仁川联",
    "Gangwon FC": "江原FC",
    "Seongnam Chunma": "城南FC",
    "Suwon City": "水原城",
    "Gimcheon Sangmu": "金泉尚武",
    "Gwangju FC": "光州FC",
    "Daejeon Citizen": "大田韩亚市民",
    "Jeju Utd": "济州联",
    "Gyeongnam": "庆南FC",
    "Jeonnam Dragons": "全南天龙",
    "Anyang": "安阳FC",
    "Bucheon": "富川FC1995",
    "Busan Park": "釜山IPark",
    "Busan": "釜山IPark",
    "Seoul": "FC首尔",
    "Daejeon": "大田韩亚市民",
    "Gwangju": "光州FC",
    "Incheon": "仁川联",
    "Gangwon": "江原FC",
    "Jeju": "济州联",
    "Suwon": "水原三星蓝翼",
    "Pohang": "浦项制铁",
    "Ulsan": "蔚山现代",
    "Jeonbuk": "全北现代",
    "Gyeongnam": "庆南FC",
    "Jeonnam": "全南天龙",
    "Anyang": "安阳FC",
    "Bucheon": "富川FC1995",
    "Sangju Sangmu": "尚州尚武",
    "Asan": "安山木FC",
    "Ansan": "安山Greeners",
    "Seongnam": "城南FC",
    "Mokpo": "木浦FC",
    "Daejeon": "大田韩亚市民",
    "Kyoto": "京都樱花",
    # 其他可能的变体
    "Suwon FC": "水原FC",
    "FC Anyang": "FC安阳",
    "Bucheon FC": "富川FC1995",
    "Gimpo": "金浦FC",
    "Seoul E-Land": "首尔衣恋",
    "Daejeon Hana": "大田韩亚市民",
}

def normalize_team_name(name: str) -> str:
    """标准化球队名称"""
    if not name:
        return name
    
    name = name.strip()
    
    # 尝试精确匹配
    if name in TEAM_NAME_MAP:
        return TEAM_NAME_MAP[name]
    
    # 尝试模糊匹配
    for key, value in TEAM_NAME_MAP.items():
        if key.lower() == name.lower():
            return value
        if key in name or name in key:
            return value
    
    return name

def update_team_names():
    """更新数据库中的球队名称为中文"""
    db = SessionLocal()
    
    try:
        # 1. 更新league_match表中的球队名称
        print("Updating league_match table...")
        matches = db.query(LeagueMatch).filter(
            LeagueMatch.league_code == 'K1'
        ).all()
        
        updated_count = 0
        for match in matches:
            new_home = normalize_team_name(match.home_team)
            new_away = normalize_team_name(match.away_team)
            
            if new_home != match.home_team or new_away != match.away_team:
                match.home_team = new_home
                match.away_team = new_away
                updated_count += 1
        
        db.commit()
        print(f"  Updated {updated_count} match records")
        
        # 2. 更新team_season_stats表中的球队名称
        print("Updating team_season_stats table...")
        from app.models.league_data_models import TeamSeasonStats
        teams = db.query(TeamSeasonStats).filter(
            TeamSeasonStats.league_code == 'K1'
        ).all()
        
        updated_teams = 0
        for team in teams:
            new_name = normalize_team_name(team.team_name)
            if new_name != team.team_name:
                team.team_name = new_name
                updated_teams += 1
        
        db.commit()
        print(f"  Updated {updated_teams} team records")
        
        # 3. 更新team_elo_log表中的球队名称
        print("Updating team_elo_log table...")
        elo_logs = db.query(TeamEloLog).filter(
            TeamEloLog.league_code == 'K1'
        ).all()
        
        updated_elo = 0
        for log in elo_logs:
            new_team = normalize_team_name(log.team_name)
            new_opponent = normalize_team_name(log.opponent)
            
            if new_team != log.team_name or new_opponent != log.opponent:
                log.team_name = new_team
                log.opponent = new_opponent
                updated_elo += 1
        
        db.commit()
        print(f"  Updated {updated_elo} Elo log records")
        
        # 4. 更新team_elo_current表中的球队名称
        print("Updating team_elo_current table...")
        current_teams = db.query(TeamEloCurrent).filter(
            TeamEloCurrent.league_code == 'K1'
        ).all()
        
        updated_current = 0
        for team in current_teams:
            new_name = normalize_team_name(team.team_name)
            if new_name != team.team_name:
                team.team_name = new_name
                updated_current += 1
        
        db.commit()
        print(f"  Updated {updated_current} current team records")
        
        print("\nTeam name update completed!")
        
    except Exception as e:
        db.rollback()
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == '__main__':
    update_team_names()
