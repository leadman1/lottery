"""
清理Elo相关表中的孤儿数据
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models.team_elo_v2 import TeamEloCurrent, TeamEloLog

def clean_orphan_data():
    db = SessionLocal()
    
    try:
        # 查找名称为空的记录
        empty_current = db.query(TeamEloCurrent).filter(
            (TeamEloCurrent.team_name == None) | (TeamEloCurrent.team_name == '')
        ).all()
        
        print(f"发现 {len(empty_current)} 条 team_elo_current 空名称记录:")
        for e in empty_current:
            print(f"  id={e.id}, team_name={repr(e.team_name)}, league={e.league_code}, elo={e.elo_rating}")
            db.delete(e)
        
        # 查找Elo日志中的空名称
        empty_logs = db.query(TeamEloLog).filter(
            (TeamEloLog.team_name == None) | (TeamEloLog.team_name == '')
        ).all()
        
        print(f"\n发现 {len(empty_logs)} 条 team_elo_log 空名称记录:")
        for log in empty_logs:
            print(f"  id={log.id}, team_name={repr(log.team_name)}, league={log.league_code}")
            db.delete(log)
        
        db.commit()
        print("\n清理完成!")
        
    except Exception as e:
        print(f"清理失败: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    clean_orphan_data()
