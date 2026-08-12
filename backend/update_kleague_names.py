"""
K联赛球队中文名称完整映射
从历史数据库提取并补充缺失的中文名
"""
import sqlite3
import os
import sys

# 添加backend到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models.league_data_models import LeagueMatch, TeamSeasonStats
from app.models.team_elo_v2 import TeamEloCurrent, TeamEloLog

# K联赛球队中文名称完整映射
TEAM_NAME_MAP = {
    # 标准强队
    "Ulsan Hyundai": "蔚山现代",
    "Jeonbuk Hyundai": "全北现代",
    "Pohang Steelers": "浦项制铁",
    "FC Seoul": "FC首尔",
    "Suwon Bluewings": "水原三星蓝翼",
    
    # 中游球队
    "Daegu FC": "大邱FC",
    "Incheon United": "仁川联",
    "Gangwon FC": "江原FC",
    "Seongnam Chunma": "城南FC",
    "Suwon City": "水原城",
    "Gimcheon Sangmu": "金泉尚武",
    "Gwangju FC": "光州FC",
    "Daejeon Citizen": "大田韩亚市民",
    "Jeju Utd": "济州联",
    
    # 历史球队
    "Gyeongnam": "庆南FC",
    "Jeonnam Dragons": "全南天龙",
    "Sangju Sangmu": "尚州尚武",
    "Seoul FC": "首尔FC",
    "Anyang": "安养FC",
    "Bucheon": "富川FC1995",
    "Busan Park": "釜山IPark",
    "Daejon Citizen": "大田市民",
    
    # 其他可能出现的名称变体
    "Suwon": "水原三星蓝翼",
    "Pohang": "浦项制铁",
    "Ulsan": "蔚山现代",
    "Jeonbuk": "全北现代",
    "Daegu": "大邱FC",
    "Incheon": "仁川联",
    "Gangwon": "江原FC",
    "Jeju": "济州联",
}

def get_chinese_name(english_name: str) -> str:
    """获取中文名称"""
    if not english_name:
        return english_name
    return TEAM_NAME_MAP.get(english_name, english_name)

def update_team_names_in_db():
    """更新数据库中的球队名称为中文"""
    db = SessionLocal()
    
    try:
        # 1. 更新 league_match 表中的球队名称
        print("更新 league_match 表...")
        matches = db.query(LeagueMatch).filter(
            LeagueMatch.league_code == 'K1'
        ).all()
        
        updated_count = 0
        for match in matches:
            changed = False
            if match.home_team:
                cn_name = get_chinese_name(match.home_team)
                if cn_name != match.home_team:
                    match.home_team = cn_name
                    changed = True
            if match.away_team:
                cn_name = get_chinese_name(match.away_team)
                if cn_name != match.away_team:
                    match.away_team = cn_name
                    changed = True
            if changed:
                updated_count += 1
        
        db.commit()
        print(f"  更新了 {updated_count} 条比赛记录")
        
        # 2. 更新 team_season_stats 表中的球队名称
        print("更新 team_season_stats 表...")
        stats = db.query(TeamSeasonStats).filter(
            TeamSeasonStats.league_code == 'K1'
        ).all()
        
        updated_count = 0
        for stat in stats:
            cn_name = get_chinese_name(stat.team_name)
            if cn_name != stat.team_name:
                stat.team_name = cn_name
                updated_count += 1
        
        db.commit()
        print(f"  更新了 {updated_count} 条球队统计记录")
        
        # 3. 更新 team_elo_current 表中的球队名称
        print("更新 team_elo_current 表...")
        elo_currents = db.query(TeamEloCurrent).filter(
            TeamEloCurrent.league_code == 'K1'
        ).all()
        
        updated_count = 0
        for elo in elo_currents:
            cn_name = get_chinese_name(elo.team_name)
            if cn_name != elo.team_name:
                elo.team_name = cn_name
                updated_count += 1
        
        db.commit()
        print(f"  更新了 {updated_count} 条Elo当前记录")
        
        # 4. 更新 team_elo_log 表中的球队名称
        print("更新 team_elo_log 表...")
        elo_logs = db.query(TeamEloLog).filter(
            TeamEloLog.league_code == 'K1'
        ).all()
        
        updated_count = 0
        for log in elo_logs:
            changed = False
            if log.team_name:
                cn_name = get_chinese_name(log.team_name)
                if cn_name != log.team_name:
                    log.team_name = cn_name
                    changed = True
            if log.opponent:
                cn_name = get_chinese_name(log.opponent)
                if cn_name != log.opponent:
                    log.opponent = cn_name
                    changed = True
            if changed:
                updated_count += 1
        
        db.commit()
        print(f"  更新了 {updated_count} 条Elo历史记录")
        
        print("\n球队名称更新完成!")
        
    except Exception as e:
        print(f"更新失败: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    update_team_names_in_db()
