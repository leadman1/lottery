"""
初始化K联赛赛程数据用于演示
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timedelta
from app.database import SessionLocal, engine
from app.models.league_data_models import LeagueMatch, LeagueStats

# 创建表
from app.database import Base
Base.metadata.create_all(bind=engine)

def init_kleague_schedule():
    db = SessionLocal()
    
    try:
        # 清空现有赛程
        db.query(LeagueMatch).filter(LeagueMatch.league_code == 'K1').delete()
        
        # K联赛2026赛季赛程数据（示例）
        matches = [
            # 第1轮
            {"match_id": "K1_2026_R1_001", "round_number": 1, "round_name": "第1轮", 
             "home_team": "蔚山现代", "away_team": "FC首尔", 
             "home_score": 2, "away_score": 1, "match_date": "2026-02-21 14:00:00", "status": "finished"},
            {"match_id": "K1_2026_R1_002", "round_number": 1, "round_name": "第1轮",
             "home_team": "全北现代", "away_team": "大邱FC",
             "home_score": 1, "away_score": 1, "match_date": "2026-02-21 16:30:00", "status": "finished"},
            {"match_id": "K1_2026_R1_003", "round_number": 1, "round_name": "第1轮",
             "home_team": "仁川联", "away_team": "济州联",
             "home_score": 0, "away_score": 2, "match_date": "2026-02-22 14:00:00", "status": "finished"},
            {"match_id": "K1_2026_R1_004", "round_number": 1, "round_name": "第1轮",
             "home_team": "浦项制铁", "away_team": "光州FC",
             "home_score": 3, "away_score": 2, "match_date": "2026-02-22 16:30:00", "status": "finished"},
            {"match_id": "K1_2026_R1_005", "round_number": 1, "round_name": "第1轮",
             "home_team": "水原三星", "away_team": "江原FC",
             "home_score": 1, "away_score": 1, "match_date": "2026-02-23 14:00:00", "status": "finished"},
            {"match_id": "K1_2026_R1_006", "round_number": 1, "round_name": "第1轮",
             "home_team": "水原城", "away_team": "大田韩亚市民",
             "home_score": 2, "away_score": 0, "match_date": "2026-02-23 16:30:00", "status": "finished"},
            
            # 第2轮
            {"match_id": "K1_2026_R2_001", "round_number": 2, "round_name": "第2轮",
             "home_team": "FC首尔", "away_team": "水原城",
             "home_score": 2, "away_score": 0, "match_date": "2026-02-28 14:00:00", "status": "finished"},
            {"match_id": "K1_2026_R2_002", "round_number": 2, "round_name": "第2轮",
             "home_team": "大邱FC", "away_team": "蔚山现代",
             "home_score": 0, "away_score": 3, "match_date": "2026-02-28 16:30:00", "status": "finished"},
            {"match_id": "K1_2026_R2_003", "round_number": 2, "round_name": "第2轮",
             "home_team": "济州联", "away_team": "浦项制铁",
             "home_score": 1, "away_score": 1, "match_date": "2026-03-01 14:00:00", "status": "finished"},
            {"match_id": "K1_2026_R2_004", "round_number": 2, "round_name": "第2轮",
             "home_team": "光州FC", "away_team": "水原三星",
             "home_score": 2, "away_score": 1, "match_date": "2026-03-01 16:30:00", "status": "finished"},
            {"match_id": "K1_2026_R2_005", "round_number": 2, "round_name": "第2轮",
             "home_team": "江原FC", "away_team": "全北现代",
             "home_score": 1, "away_score": 2, "match_date": "2026-03-02 14:00:00", "status": "finished"},
            {"match_id": "K1_2026_R2_006", "round_number": 2, "round_name": "第2轮",
             "home_team": "大田韩亚市民", "away_team": "仁川联",
             "home_score": 1, "away_score": 0, "match_date": "2026-03-02 16:30:00", "status": "finished"},
            
            # 第3轮
            {"match_id": "K1_2026_R3_001", "round_number": 3, "round_name": "第3轮",
             "home_team": "蔚山现代", "away_team": "江原FC",
             "home_score": 2, "away_score": 0, "match_date": "2026-03-07 14:00:00", "status": "finished"},
            {"match_id": "K1_2026_R3_002", "round_number": 3, "round_name": "第3轮",
             "home_team": "全北现代", "away_team": "FC首尔",
             "home_score": 1, "away_score": 1, "match_date": "2026-03-07 16:30:00", "status": "finished"},
            {"match_id": "K1_2026_R3_003", "round_number": 3, "round_name": "第3轮",
             "home_team": "水原三星", "away_team": "济州联",
             "home_score": 1, "away_score": 2, "match_date": "2026-03-08 14:00:00", "status": "finished"},
            {"match_id": "K1_2026_R3_004", "round_number": 3, "round_name": "第3轮",
             "home_team": "仁川联", "away_team": "光州FC",
             "home_score": None, "away_score": None, "match_date": "2026-03-08 16:30:00", "status": "scheduled"},
            {"match_id": "K1_2026_R3_005", "round_number": 3, "round_name": "第3轮",
             "home_team": "浦项制铁", "away_team": "大田韩亚市民",
             "home_score": None, "away_score": None, "match_date": "2026-03-09 14:00:00", "status": "scheduled"},
            {"match_id": "K1_2026_R3_006", "round_number": 3, "round_name": "第3轮",
             "home_team": "水原城", "away_team": "大邱FC",
             "home_score": None, "away_score": None, "match_date": "2026-03-09 16:30:00", "status": "scheduled"},
        ]
        
        for m in matches:
            match = LeagueMatch(
                match_id=m["match_id"],
                league_code="K1",
                season="2026",
                round_number=m["round_number"],
                round_name=m["round_name"],
                home_team=m["home_team"],
                away_team=m["away_team"],
                home_score=m.get("home_score"),
                away_score=m.get("away_score"),
                match_date=datetime.strptime(m["match_date"], "%Y-%m-%d %H:%M:%S"),
                status=m["status"]
            )
            db.add(match)
        
        # 更新联赛统计
        finished_matches = [m for m in matches if m["status"] == "finished"]
        total_matches = len(finished_matches)
        total_goals = sum(m["home_score"] + m["away_score"] for m in finished_matches)
        avg_goals = total_goals / total_matches if total_matches > 0 else 0
        home_wins = sum(1 for m in finished_matches if m["home_score"] > m["away_score"])
        draws = sum(1 for m in finished_matches if m["home_score"] == m["away_score"])
        away_wins = sum(1 for m in finished_matches if m["home_score"] < m["away_score"])
        
        stats = db.query(LeagueStats).filter(
            LeagueStats.league_code == "K1",
            LeagueStats.season == "2026"
        ).first()
        
        if stats:
            stats.total_matches = total_matches
            stats.total_goals = total_goals
            stats.avg_goals = avg_goals
            stats.home_wins = home_wins
            stats.draws = draws
            stats.away_wins = away_wins
            stats.home_win_rate = home_wins / total_matches * 100 if total_matches > 0 else 0
            stats.draw_rate = draws / total_matches * 100 if total_matches > 0 else 0
            stats.away_win_rate = away_wins / total_matches * 100 if total_matches > 0 else 0
        else:
            stats = LeagueStats(
                league_code="K1",
                season="2026",
                total_matches=total_matches,
                total_goals=total_goals,
                avg_goals=avg_goals,
                home_wins=home_wins,
                draws=draws,
                away_wins=away_wins,
                home_win_rate=home_wins / total_matches * 100 if total_matches > 0 else 0,
                draw_rate=draws / total_matches * 100 if total_matches > 0 else 0,
                away_win_rate=away_wins / total_matches * 100 if total_matches > 0 else 0,
            )
            db.add(stats)
        
        db.commit()
        print(f"[OK] K-league schedule initialized! Added {len(matches)} matches")
        print(f"   - Finished: {len([m for m in matches if m['status'] == 'finished'])} matches")
        print(f"   - Scheduled: {len([m for m in matches if m['status'] == 'scheduled'])} matches")
        
    except Exception as e:
        db.rollback()
        print(f"[ERROR] Init failed: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    init_kleague_schedule()
