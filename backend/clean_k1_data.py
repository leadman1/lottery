"""
清理K联赛所有数据，重新开始
"""
import sqlite3
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, engine
from app.models.league_data_models import LeagueSeason, TeamSeasonStats, LeagueMatch, LeagueStats
from app.models.team_elo_v2 import TeamEloCurrent, TeamEloLog

def clean_k1_data():
    """清理K1联赛所有数据"""
    db = SessionLocal()
    
    try:
        print("开始清理K1联赛数据...")
        
        # 删除Elo记录
        log_count = db.query(TeamEloLog).filter(TeamEloLog.league_code == 'K1').delete()
        print(f"  删除 TeamEloLog: {log_count} 条")
        
        current_count = db.query(TeamEloCurrent).filter(TeamEloCurrent.league_code == 'K1').delete()
        print(f"  删除 TeamEloCurrent: {current_count} 条")
        
        # 删除比赛记录
        match_count = db.query(LeagueMatch).filter(LeagueMatch.league_code == 'K1').delete()
        print(f"  删除 LeagueMatch: {match_count} 条")
        
        # 删除球队统计
        stats_count = db.query(TeamSeasonStats).filter(TeamSeasonStats.league_code == 'K1').delete()
        print(f"  删除 TeamSeasonStats: {stats_count} 条")
        
        # 删除赛季记录
        season_count = db.query(LeagueSeason).filter(LeagueSeason.league_code == 'K1').delete()
        print(f"  删除 LeagueSeason: {season_count} 条")
        
        db.commit()
        print("\n清理完成!")
        
    except Exception as e:
        print(f"清理失败: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    clean_k1_data()
