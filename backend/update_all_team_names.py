"""
更新所有球队名称为中文
"""
import sqlite3
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models.league_data_models import LeagueMatch, TeamSeasonStats
from app.models.team_elo_v2 import TeamEloCurrent, TeamEloLog

# 完整的K联赛球队中文名称映射
TEAM_NAME_MAP = {
    # 标准强队
    "Ulsan Hyundai": "蔚山现代",
    "Jeonbuk Hyundai": "全北现代",
    "Pohang Steelers": "浦项制铁",
    "FC Seoul": "FC首尔",
    "Suwon Bluewings": "水原三星蓝翼",
    "Seoul FC": "FC首尔",
    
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
    "Anyang": "安养FC",
    "Bucheon": "富川FC1995",
    "Busan Park": "釜山IPark",
    "Daejon Citizen": "大田市民",
    
    # 名称变体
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
    if not english_name:
        return english_name
    return TEAM_NAME_MAP.get(english_name, english_name)

def update_all_team_names():
    """更新所有表中的球队名称为中文"""
    db = SessionLocal()
    
    try:
        updated_counts = {}
        
        # 1. 更新 league_match 表
        print("更新 league_match 表...")
        matches = db.query(LeagueMatch).filter(
            LeagueMatch.league_code == 'K1'
        ).all()
        
        count = 0
        for m in matches:
            changed = False
            if m.home_team:
                cn = get_chinese_name(m.home_team)
                if cn != m.home_team:
                    m.home_team = cn
                    changed = True
            if m.away_team:
                cn = get_chinese_name(m.away_team)
                if cn != m.away_team:
                    m.away_team = cn
                    changed = True
            if changed:
                count += 1
        
        db.commit()
        updated_counts['league_match'] = count
        print(f"  更新了 {count} 条记录")
        
        # 2. 更新 team_season_stats 表
        print("更新 team_season_stats 表...")
        stats = db.query(TeamSeasonStats).filter(
            TeamSeasonStats.league_code == 'K1'
        ).all()
        
        count = 0
        for s in stats:
            cn = get_chinese_name(s.team_name)
            if cn != s.team_name:
                s.team_name = cn
                count += 1
        
        db.commit()
        updated_counts['team_season_stats'] = count
        print(f"  更新了 {count} 条记录")
        
        # 3. 更新 team_elo_current 表
        print("更新 team_elo_current 表...")
        elos = db.query(TeamEloCurrent).filter(
            TeamEloCurrent.league_code == 'K1'
        ).all()
        
        count = 0
        for e in elos:
            cn = get_chinese_name(e.team_name)
            if cn != e.team_name:
                e.team_name = cn
                count += 1
        
        db.commit()
        updated_counts['team_elo_current'] = count
        print(f"  更新了 {count} 条记录")
        
        # 4. 更新 team_elo_log 表
        print("更新 team_elo_log 表...")
        logs = db.query(TeamEloLog).filter(
            TeamEloLog.league_code == 'K1'
        ).all()
        
        count = 0
        for log in logs:
            changed = False
            if log.team_name:
                cn = get_chinese_name(log.team_name)
                if cn != log.team_name:
                    log.team_name = cn
                    changed = True
            if log.opponent:
                cn = get_chinese_name(log.opponent)
                if cn != log.opponent:
                    log.opponent = cn
                    changed = True
            if changed:
                count += 1
        
        db.commit()
        updated_counts['team_elo_log'] = count
        print(f"  更新了 {count} 条记录")
        
        print("\n更新完成!")
        print(f"总共更新了 {sum(updated_counts.values())} 条记录")
        
        # 验证更新结果
        print("\n=== 验证更新结果 ===")
        cursor = db.execute("SELECT DISTINCT team_name FROM team_season_stats WHERE league_code='K1' ORDER BY team_name")
        teams = cursor.fetchall()
        print(f"球队数量: {len(teams)}")
        for t in teams:
            print(f"  {t[0]}")
        
    except Exception as e:
        print(f"更新失败: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    update_all_team_names()
