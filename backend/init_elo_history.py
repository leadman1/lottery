"""
初始化球队Elo历史数据用于演示
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timedelta
from app.database import SessionLocal
from app.models.team_elo_v2 import TeamEloLog

def init_elo_history():
    db = SessionLocal()
    
    try:
        # 为蔚山现代添加Elo历史
        team_name = "蔚山现代"
        league_code = "K1"
        
        # 清除现有历史
        db.query(TeamEloLog).filter(
            TeamEloLog.league_code == league_code,
            TeamEloLog.team_name == team_name
        ).delete()
        
        # 生成模拟历史数据
        base_elo = 1650
        current_elo = base_elo
        base_date = datetime(2026, 2, 21)
        
        # 近10场比赛历史
        opponents = [
            ("FC首尔", True, 2, 1, 1.0),
            ("大邱FC", False, 3, 0, 0.0),
            ("仁川联", True, 3, 1, 1.0),
            ("浦项制铁", False, 1, 1, 0.5),
            ("水原三星", True, 2, 0, 1.0),
            ("江原FC", False, 2, 0, 0.0),
            ("全北现代", True, 2, 1, 1.0),
            ("济州联", False, 1, 0, 1.0),
            ("光州FC", True, 1, 1, 0.5),
            ("大田韩亚市民", False, 3, 2, 1.0),
        ]
        
        for i, (opponent, is_home, home_score, away_score, result) in enumerate(opponents):
            elo_change = 15 if result == 1.0 else -15 if result == 0.0 else 0
            if is_home:
                actual_home_score = home_score
                actual_away_score = away_score
            else:
                actual_home_score = away_score
                actual_away_score = home_score
            
            log = TeamEloLog(
                league_code=league_code,
                team_name=team_name,
                opponent=opponent,
                is_home=1 if is_home else 0,
                round_number=10 - i,
                match_date=base_date - timedelta(days=i*7),
                elo_before=current_elo,
                elo_after=current_elo + elo_change,
                elo_change=elo_change,
                home_score=actual_home_score,
                away_score=actual_away_score,
                actual_result=result,
                expected_result=0.7 if current_elo > 1600 else 0.5,
            )
            db.add(log)
            current_elo += elo_change
        
        # 为全北现代添加历史
        team_name2 = "全北现代"
        db.query(TeamEloLog).filter(
            TeamEloLog.league_code == league_code,
            TeamEloLog.team_name == team_name2
        ).delete()
        
        base_elo2 = 1580
        current_elo2 = base_elo2
        
        opponents2 = [
            ("大邱FC", True, 1, 1, 0.5),
            ("江原FC", False, 2, 1, 1.0),
            ("FC首尔", True, 1, 2, 0.0),
            ("水原城", False, 1, 0, 0.0),
            ("仁川联", True, 3, 0, 1.0),
            ("济州联", False, 2, 1, 1.0),
            ("光州FC", True, 1, 1, 0.5),
            ("浦项制铁", False, 2, 0, 0.0),
            ("大田韩亚市民", True, 2, 1, 1.0),
            ("蔚山现代", False, 2, 1, 0.0),
        ]
        
        for i, (opponent, is_home, home_score, away_score, result) in enumerate(opponents2):
            elo_change = 12 if result == 1.0 else -18 if result == 0.0 else 0
            if is_home:
                actual_home_score = home_score
                actual_away_score = away_score
            else:
                actual_home_score = away_score
                actual_away_score = home_score
            
            log = TeamEloLog(
                league_code=league_code,
                team_name=team_name2,
                opponent=opponent,
                is_home=1 if is_home else 0,
                round_number=10 - i,
                match_date=base_date - timedelta(days=i*7),
                elo_before=current_elo2,
                elo_after=current_elo2 + elo_change,
                elo_change=elo_change,
                home_score=actual_home_score,
                away_score=actual_away_score,
                actual_result=result,
                expected_result=0.6 if current_elo2 > 1550 else 0.5,
            )
            db.add(log)
            current_elo2 += elo_change
        
        db.commit()
        print("[OK] Elo history initialized for Ulsan Hyundai and Jeonbuk Hyundai")
        
    except Exception as e:
        db.rollback()
        print(f"[ERROR] Init failed: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    init_elo_history()
