"""
计算K联赛每个赛季的Elo评分
从2009年开始，按时间顺序处理每场比赛
"""
import sqlite3
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models.team_elo_v2 import TeamEloCurrent, TeamEloLog
from app.models.league_data_models import LeagueMatch

# Elo参数
K_FACTOR = 32  # K值
HOME_ADVANTAGE = 50  # 主场优势

def calculate_elo_for_season(league_code: str, season: str):
    """计算单个赛季的Elo"""
    db = SessionLocal()
    
    try:
        print(f"\nCalculating Elo for {league_code} {season}...")
        
        # 获取该赛季所有已完成比赛，按日期排序
        matches = db.query(LeagueMatch).filter(
            LeagueMatch.league_code == league_code,
            LeagueMatch.season == season,
            LeagueMatch.status == 'finished',
            LeagueMatch.home_score.isnot(None)
        ).order_by(LeagueMatch.match_date).all()
        
        print(f"  Found {len(matches)} finished matches")
        
        if not matches:
            return
        
        # 获取初始Elo（使用当前Elo或默认1500）
        team_elo = {}
        for match in matches:
            for team_name in [match.home_team, match.away_team]:
                if team_name not in team_elo:
                    current = db.query(TeamEloCurrent).filter(
                        TeamEloCurrent.league_code == league_code,
                        TeamEloCurrent.team_name == team_name
                    ).first()
                    
                    if current:
                        team_elo[team_name] = current.elo_rating
                    else:
                        team_elo[team_name] = 1500.0
        
        # 处理每场比赛
        for match in matches:
            home_team = match.home_team
            away_team = match.away_team
            home_score = match.home_score
            away_score = match.away_score
            
            if home_team not in team_elo:
                team_elo[home_team] = 1500.0
            if away_team not in team_elo:
                team_elo[away_team] = 1500.0
            
            elo_home_before = team_elo[home_team]
            elo_away_before = team_elo[away_team]
            
            # 计算预期胜率
            expected_home = 1 / (1 + 10 ** ((elo_away_before - elo_home_before - HOME_ADVANTAGE) / 400))
            expected_away = 1 / (1 + 10 ** ((elo_home_before + HOME_ADVANTAGE - elo_away_before) / 400))
            
            # 计算实际结果
            if home_score > away_score:
                actual_home = 1.0
                actual_away = 0.0
            elif home_score < away_score:
                actual_home = 0.0
                actual_away = 1.0
            else:
                actual_home = 0.5
                actual_away = 0.5
            
            # 计算Elo变化
            elo_home_change = K_FACTOR * (actual_home - expected_home)
            elo_away_change = K_FACTOR * (actual_away - expected_away)
            
            # 更新Elo
            elo_home_after = elo_home_before + elo_home_change
            elo_away_after = elo_away_before + elo_away_change
            
            team_elo[home_team] = elo_home_after
            team_elo[away_team] = elo_away_after
            
            # 记录Elo变化
            log_home = TeamEloLog(
                league_code=league_code,
                team_name=home_team,
                opponent=away_team,
                is_home=1,
                round_number=match.round_number or 0,
                match_date=match.match_date,
                elo_before=elo_home_before,
                elo_after=elo_home_after,
                elo_change=elo_home_change,
                actual_result=actual_home,
                expected_result=expected_home,
                home_score=home_score,
                away_score=away_score,
            )
            db.add(log_home)
            
            log_away = TeamEloLog(
                league_code=league_code,
                team_name=away_team,
                opponent=home_team,
                is_home=0,
                round_number=match.round_number or 0,
                match_date=match.match_date,
                elo_before=elo_away_before,
                elo_after=elo_away_after,
                elo_change=elo_away_change,
                actual_result=actual_away,
                expected_result=expected_away,
                home_score=home_score,
                away_score=away_score,
            )
            db.add(log_away)
        
        db.commit()
        
        # 更新TeamEloCurrent
        for team_name, elo_rating in team_elo.items():
            current = db.query(TeamEloCurrent).filter(
                TeamEloCurrent.league_code == league_code,
                TeamEloCurrent.team_name == team_name
            ).first()
            
            if current:
                current.elo_rating = elo_rating
                current.match_count = (current.match_count or 0) + sum(
                    1 for m in matches if m.home_team == team_name or m.away_team == team_name
                )
                current.win_count = sum(
                    1 for m in matches 
                    if (m.home_team == team_name and m.home_score > m.away_score) or
                       (m.away_team == team_name and m.away_score > m.home_score)
                )
            else:
                win_count = sum(
                    1 for m in matches 
                    if (m.home_team == team_name and m.home_score > m.away_score) or
                       (m.away_team == team_name and m.away_score > m.home_score)
                )
                match_count = sum(
                    1 for m in matches if m.home_team == team_name or m.away_team == team_name
                )
                current = TeamEloCurrent(
                    league_code=league_code,
                    team_name=team_name,
                    elo_rating=elo_rating,
                    match_count=match_count,
                    win_count=win_count,
                    draw_count=0,
                    loss_count=0,
                )
                db.add(current)
        
        db.commit()
        print(f"  Committed Elo calculations")
        
    except Exception as e:
        db.rollback()
        print(f"  Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

def main():
    """主函数"""
    db = SessionLocal()
    
    try:
        # 获取所有K1赛季
        from app.models.league_data_models import LeagueSeason
        seasons = db.query(LeagueSeason).filter(
            LeagueSeason.league_code == 'K1'
        ).order_by(LeagueSeason.season).all()
        
        print(f"Found {len(seasons)} K1 seasons")
        print("=" * 50)
        
        for season_record in seasons:
            calculate_elo_for_season('K1', season_record.season)
        
        print("\n" + "=" * 50)
        print("Elo calculation completed!")
        
    finally:
        db.close()

if __name__ == '__main__':
    main()
