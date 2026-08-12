"""
K联赛Elo计算脚本（按日期顺序）
- 按比赛日期顺序计算Elo，不依赖轮次标签
"""
import os
import sys
from datetime import datetime
from collections import defaultdict

from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models.team_elo_v2 import TeamEloCurrent, TeamEloLog, TeamEloRound
from app.models.league_data_models import LeagueMatch

K_FACTOR = 32
HOME_ADVANTAGE = 50
INITIAL_ELO = 1500

def expected_score(rating_a: float, rating_b: float) -> float:
    return 1.0 / (1.0 + 10 ** ((rating_b - rating_a) / 400))

def calculate_actual_result(home_score: int, away_score: int) -> float:
    if home_score > away_score:
        return 1.0
    elif home_score < away_score:
        return 0.0
    else:
        return 0.5

def calculate_elo(league_code: str):
    db = SessionLocal()
    
    try:
        print(f"开始计算 {league_code} 联赛Elo...")
        
        # 清空Elo记录
        print("清空旧的Elo记录...")
        db.query(TeamEloLog).filter(TeamEloLog.league_code == league_code).delete()
        db.query(TeamEloCurrent).filter(TeamEloCurrent.league_code == league_code).delete()
        db.query(TeamEloRound).filter(TeamEloRound.league_code == league_code).delete()
        db.commit()
        
        # 获取所有赛季（按时间顺序）
        seasons_data = db.execute(text(
            f"SELECT DISTINCT season FROM league_match WHERE league_code='{league_code}' ORDER BY season"
        )).fetchall()
        seasons = [s[0] for s in seasons_data]
        
        print(f"发现 {len(seasons)} 个赛季: {seasons}")
        
        # 全局Elo字典（跨赛季累计）
        elo_current = {}
        
        for season in seasons:
            print(f"\n处理赛季: {season}")
            
            # 获取该赛季所有已完成比赛，按日期排序
            matches = db.query(LeagueMatch).filter(
                LeagueMatch.league_code == league_code,
                LeagueMatch.season == season,
                LeagueMatch.status == 'finished',
                LeagueMatch.home_score.isnot(None)
            ).order_by(LeagueMatch.match_date).all()
            
            if not matches:
                continue
            
            # 按日期分组
            matches_by_date = defaultdict(list)
            for match in matches:
                date_key = match.match_date.strftime('%Y-%m-%d') if match.match_date else 'unknown'
                matches_by_date[date_key].append(match)
            
            sorted_dates = sorted(matches_by_date.keys())
            print(f"  赛季 {season} 有 {len(sorted_dates)} 个比赛日")
            
            round_counter = 0
            for date_key in sorted_dates:
                date_matches = matches_by_date[date_key]
                round_counter += 1
                
                # 处理该日每场比赛
                for match in date_matches:
                    home_team = match.home_team
                    away_team = match.away_team
                    
                    if home_team not in elo_current:
                        elo_current[home_team] = INITIAL_ELO
                    if away_team not in elo_current:
                        elo_current[away_team] = INITIAL_ELO
                    
                    home_elo_before = elo_current[home_team]
                    away_elo_before = elo_current[away_team]
                    
                    home_expected = expected_score(home_elo_before + HOME_ADVANTAGE, away_elo_before)
                    away_expected = expected_score(away_elo_before, home_elo_before + HOME_ADVANTAGE)
                    
                    actual_result = calculate_actual_result(match.home_score or 0, match.away_score or 0)
                    
                    home_elo_change = K_FACTOR * (actual_result - home_expected)
                    away_elo_change = K_FACTOR * ((1 - actual_result) - away_expected)
                    
                    elo_current[home_team] = home_elo_before + home_elo_change
                    elo_current[away_team] = away_elo_before + away_elo_change
                    
                    # 记录Elo日志
                    home_log = TeamEloLog(
                        league_code=league_code,
                        team_name=home_team,
                        opponent=away_team,
                        is_home=True,
                        match_date=match.match_date,
                        round_number=round_counter,
                        elo_before=home_elo_before,
                        elo_after=elo_current[home_team],
                        elo_change=home_elo_change,
                        opponent_elo_before=away_elo_before,
                        actual_result=actual_result
                    )
                    away_log = TeamEloLog(
                        league_code=league_code,
                        team_name=away_team,
                        opponent=home_team,
                        is_home=False,
                        match_date=match.match_date,
                        round_number=round_counter,
                        elo_before=away_elo_before,
                        elo_after=elo_current[away_team],
                        elo_change=away_elo_change,
                        opponent_elo_before=home_elo_before,
                        actual_result=1 - actual_result
                    )
                    db.add(home_log)
                    db.add(away_log)
                
                # 保存该轮Elo快照
                match_date = date_matches[0].match_date if date_matches else datetime.now()
                round_name = f"第{round_counter}轮"
                
                for team_name, elo in elo_current.items():
                    round_snapshot = TeamEloRound(
                        league_code=league_code,
                        season=season,
                        team_name=team_name,
                        round_number=round_counter,
                        round_name=round_name,
                        match_date=match_date,
                        elo=elo
                    )
                    db.add(round_snapshot)
                
                print(f"  第{round_counter}轮 ({date_key}) 完成，{len(elo_current)} 支球队Elo快照")
                db.commit()
        
        # 保存当前Elo
        print("\n保存当前Elo...")
        for team_name, elo in elo_current.items():
            team_elo = TeamEloCurrent(
                league_code=league_code,
                team_name=team_name,
                elo_rating=elo,
                updated_at=datetime.now()
            )
            db.add(team_elo)
        
        db.commit()
        
        print(f"\nElo计算完成!")
        
        # 显示排名
        print("\n当前Elo排名 (Top 10):")
        sorted_elo = sorted(elo_current.items(), key=lambda x: x[1], reverse=True)
        for i, (team, elo) in enumerate(sorted_elo[:10], 1):
            print(f"  {i}. {team}: {elo:.1f}")
        
    except Exception as e:
        print(f"计算失败: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    calculate_elo("K1")
