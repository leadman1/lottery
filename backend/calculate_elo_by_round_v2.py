"""
按轮次计算Elo - 简化版
使用原始球队名称，不做名称转换
"""
import os
import sys
import re
from datetime import datetime
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models.team_elo_v2 import TeamEloCurrent, TeamEloLog, TeamEloRound
from app.models.league_data_models import LeagueMatch
from sqlalchemy import text

# Elo参数
K_FACTOR = 32
HOME_ADVANTAGE = 50
INITIAL_ELO = 1500

def expected_score(rating_a: float, rating_b: float) -> float:
    return 1.0 / (1.0 + 10 ** ((rating_b - rating_a) / 400))

def calculate_actual_result(home_score, away_score):
    if home_score > away_score:
        return 1.0
    elif home_score < away_score:
        return 0.0
    return 0.5

def extract_round_number(round_name):
    """从轮次名称提取数字"""
    if not round_name:
        return 0
    match = re.search(r'^第(\d+)轮$', str(round_name))
    if match:
        return int(match.group(1))
    return 0

def calculate_elo_by_round(league_code: str):
    """按轮次计算Elo，每轮结束后保存快照"""
    db = SessionLocal()
    
    try:
        print(f"开始按轮次计算 {league_code} 联赛Elo...")
        
        # 清空该联赛的Elo记录
        print("清空旧的Elo记录...")
        db.query(TeamEloLog).filter(TeamEloLog.league_code == league_code).delete()
        db.query(TeamEloCurrent).filter(TeamEloCurrent.league_code == league_code).delete()
        db.query(TeamEloRound).filter(TeamEloRound.league_code == league_code).delete()
        db.commit()
        
        # 获取所有赛季
        seasons_data = db.execute(text(
            f"SELECT DISTINCT season FROM league_match WHERE league_code='{league_code}' ORDER BY season"
        )).fetchall()
        seasons = [s[0] for s in seasons_data]
        
        print(f"发现 {len(seasons)} 个赛季")
        
        # 全局Elo字典（跨赛季累计）
        elo_current = {}  # {team_name: elo}
        
        for season in seasons:
            print(f"\n处理赛季: {season}")
            
            # 获取该赛季所有已完成比赛
            matches = db.query(LeagueMatch).filter(
                LeagueMatch.league_code == league_code,
                LeagueMatch.season == season,
                LeagueMatch.status == 'finished',
                LeagueMatch.home_score.isnot(None)
            ).order_by(LeagueMatch.match_date).all()
            
            if not matches:
                print(f"  赛季 {season} 没有比赛")
                continue
            
            # 按原始轮次分组（只匹配 "第X轮" 格式）
            rounds_data = {}
            for match in matches:
                round_name = match.round_name or ''
                if re.match(r'^第\d+轮$', round_name):
                    round_num = extract_round_number(round_name)
                    if round_name not in rounds_data:
                        rounds_data[round_name] = {
                            'matches': [],
                            'round_number': round_num
                        }
                    rounds_data[round_name]['matches'].append(match)
            
            # 按轮次数字排序
            sorted_rounds = sorted(rounds_data.keys(), key=lambda x: rounds_data[x]['round_number'])
            
            if not sorted_rounds:
                print(f"  警告: 该赛季没有标准轮次数据，跳过")
                continue
                
            print(f"  赛季 {season} 有 {len(sorted_rounds)} 轮")
            
            # 获取该赛季所有球队（只处理有比赛的球队）
            season_teams = set()
            for round_name in sorted_rounds:
                for m in rounds_data[round_name]['matches']:
                    season_teams.add(m.home_team)
                    season_teams.add(m.away_team)
            
            # 为新球队初始化Elo
            for team in season_teams:
                if team not in elo_current:
                    elo_current[team] = INITIAL_ELO
            
            print(f"  本赛季参赛球队: {len(season_teams)}")
            
            # 按轮次处理比赛
            for round_idx, round_name in enumerate(sorted_rounds, 1):
                round_info = rounds_data[round_name]
                round_matches = round_info['matches']
                round_display_num = round_info['round_number']
                
                # 处理该轮每场比赛
                for match in round_matches:
                    home_team = match.home_team
                    away_team = match.away_team
                    
                    home_elo_before = elo_current.get(home_team, INITIAL_ELO)
                    away_elo_before = elo_current.get(away_team, INITIAL_ELO)
                    
                    # 计算期望得分
                    home_expected = expected_score(home_elo_before + HOME_ADVANTAGE, away_elo_before)
                    away_expected = expected_score(away_elo_before, home_elo_before + HOME_ADVANTAGE)
                    
                    # 计算实际结果
                    actual_result = calculate_actual_result(match.home_score, match.away_score)
                    
                    # 计算Elo变化
                    home_elo_change = K_FACTOR * (actual_result - home_expected)
                    away_elo_change = K_FACTOR * ((1 - actual_result) - away_expected)
                    
                    # 更新Elo
                    elo_current[home_team] = home_elo_before + home_elo_change
                    elo_current[away_team] = away_elo_before + away_elo_change
                    
                    # 记录Elo变化日志
                    home_log = TeamEloLog(
                        league_code=league_code,
                        team_name=home_team,
                        opponent=away_team,
                        is_home=True,
                        match_date=match.match_date,
                        round_number=match.round_number,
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
                        round_number=match.round_number,
                        elo_before=away_elo_before,
                        elo_after=elo_current[away_team],
                        elo_change=away_elo_change,
                        opponent_elo_before=home_elo_before,
                        actual_result=1 - actual_result
                    )
                    db.add(home_log)
                    db.add(away_log)
                
                # 该轮比赛结束后，保存Elo快照（只保存本赛季有比赛的球队）
                round_name_display = f"第{round_display_num}轮"
                
                for team_name in season_teams:
                    elo = elo_current.get(team_name, INITIAL_ELO)
                    round_snapshot = TeamEloRound(
                        league_code=league_code,
                        season=season,
                        team_name=team_name,
                        round_number=round_display_num,
                        round_name=round_name_display,
                        match_date=round_matches[0].match_date,
                        elo=elo
                    )
                    db.add(round_snapshot)
                
                print(f"  {round_name_display} 完成，{len(season_teams)} 支球队Elo快照")
                
                # 每轮提交一次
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
        
        # 显示部分结果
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
    calculate_elo_by_round("K1")
