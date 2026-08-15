"""
K联赛每轮积分榜计算脚本
- 使用原始轮次标签分组，每轮结束后保存积分榜
"""
import os
import sys
import re
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models.league_data_models import LeagueMatch, TeamSeasonStats
from sqlalchemy import text

def extract_round_number(round_name):
    """从轮次名称提取数字"""
    if not round_name:
        return 0
    match = re.search(r'^第(\d+)轮$', str(round_name))
    if match:
        return int(match.group(1))
    return 0

def calculate_standings_by_round(league_code: str):
    """计算每轮积分榜（按原始轮次分组）"""
    from app.database import SessionLocal
    from app.models.league_data_models import LeagueMatch, TeamSeasonStats
    from sqlalchemy import text
    
    db = SessionLocal()
    
    try:
        print(f"开始计算 {league_code} 联赛每轮积分榜（按原始轮次）...")
        
        # 清空该联赛的积分榜数据（使用原生SQL确保立即生效）
        print("清空旧的积分榜数据...")
        db.execute(text(f"DELETE FROM team_season_stats WHERE league_code='{league_code}'"))
        db.commit()
        print("清空完成!")
        
        # 获取所有赛季
        seasons_data = db.execute(text(
            f"SELECT DISTINCT season FROM league_match WHERE league_code='{league_code}' ORDER BY season"
        )).fetchall()
        seasons = [s[0] for s in seasons_data]
        
        print(f"发现 {len(seasons)} 个赛季: {seasons}")
        
        for season in seasons:
            print(f"\n处理赛季: {season}")
            
            # 获取该赛季所有已完成比赛，按轮次分组
            matches = db.query(LeagueMatch).filter(
                LeagueMatch.league_code == league_code,
                LeagueMatch.season == season,
                LeagueMatch.status.in_(['finished', 'FINISHED', 'FINISH']),
                LeagueMatch.home_score.isnot(None)
            ).order_by(
                LeagueMatch.round_name,
                LeagueMatch.match_date
            ).all()
            
            if not matches:
                continue
            
            # 按原始轮次分组（只匹配常规赛，排除冠军组/保级组/附加赛）
            rounds_data = {}
            for match in matches:
                round_name = match.round_name or ''
                # 只匹配"第X轮"格式（常规赛），排除"冠军组第X轮"、"保级组第X轮"、"附加赛第X轮"
                # 常规赛格式: "第1轮", "第22轮"等
                match_result = re.match(r'^第(\d+)轮$', round_name)
                if match_result:
                    round_num = int(match_result.group(1))
                    if round_name not in rounds_data:
                        rounds_data[round_name] = {
                            'matches': [],
                            'round_number': round_num
                        }
                    rounds_data[round_name]['matches'].append(match)
            
            # 按轮次数字排序
            sorted_rounds = sorted(rounds_data.keys(), 
                key=lambda x: rounds_data[x]['round_number'])
            
            print(f"  发现 {len(sorted_rounds)} 轮比赛")
            
            # 初始化球队统计（跨轮次累计）
            teams = set()
            for round_name in sorted_rounds:
                for m in rounds_data[round_name]['matches']:
                    teams.add(m.home_team)
                    teams.add(m.away_team)
            teams = sorted(list(teams))
            print(f"  球队数: {len(teams)}")
            
            stats = {team: {
                'points': 0, 'played': 0, 'wins': 0, 'draws': 0, 'losses': 0,
                'goals_for': 0, 'goals_against': 0,
                'home_played': 0, 'home_wins': 0, 'home_draws': 0, 'home_losses': 0,
                'home_goals_for': 0, 'home_goals_against': 0,
                'away_played': 0, 'away_wins': 0, 'away_draws': 0, 'away_losses': 0,
                'away_goals_for': 0, 'away_goals_against': 0,
            } for team in teams}
            
            # 按轮次处理比赛
            for round_idx, round_name in enumerate(sorted_rounds, 1):
                round_info = rounds_data[round_name]
                round_matches = round_info['matches']
                round_number = round_info['round_number']
                
                # 处理该轮比赛
                for match in round_matches:
                    home, away = match.home_team, match.away_team
                    hs, as_ = match.home_score or 0, match.away_score or 0
                    
                    # 更新统计
                    stats[home]['played'] += 1
                    stats[away]['played'] += 1
                    stats[home]['goals_for'] += hs
                    stats[home]['goals_against'] += as_
                    stats[away]['goals_for'] += as_
                    stats[away]['goals_against'] += hs
                    
                    # 主场统计
                    stats[home]['home_played'] += 1
                    stats[home]['home_goals_for'] += hs
                    stats[home]['home_goals_against'] += as_
                    
                    # 客场统计
                    stats[away]['away_played'] += 1
                    stats[away]['away_goals_for'] += as_
                    stats[away]['away_goals_against'] += hs
                    
                    if hs > as_:
                        stats[home]['wins'] += 1
                        stats[home]['points'] += 3
                        stats[home]['home_wins'] += 1
                        stats[away]['losses'] += 1
                        stats[away]['away_losses'] += 1
                    elif hs < as_:
                        stats[away]['wins'] += 1
                        stats[away]['points'] += 3
                        stats[away]['away_wins'] += 1
                        stats[home]['losses'] += 1
                        stats[home]['home_losses'] += 1
                    else:
                        stats[home]['draws'] += 1
                        stats[home]['points'] += 1
                        stats[home]['home_draws'] += 1
                        stats[away]['draws'] += 1
                        stats[away]['points'] += 1
                        stats[away]['away_draws'] += 1
                
                # 计算排名
                sorted_teams = sorted(stats.items(), key=lambda x: (
                    x[1]['points'],
                    x[1]['goals_for'] - x[1]['goals_against'],
                    x[1]['goals_for']
                ), reverse=True)
                
                # 保存该轮积分榜（使用原始轮次名称作为标识）
                for pos, (team_name, s) in enumerate(sorted_teams, 1):
                    # 先删除可能存在的记录
                    db.execute(text(
                        f"DELETE FROM team_season_stats WHERE league_code='{league_code}' AND season='{season}' AND round_number={round_number} AND team_name=:team_name"
                    ), {'team_name': team_name})
                    
                    record = TeamSeasonStats(
                        league_code=league_code,
                        season=season,
                        round_number=round_number,  # 使用原始轮次数字
                        team_name=team_name,
                        position=pos,
                        points=s['points'],
                        played=s['played'],
                        wins=s['wins'],
                        draws=s['draws'],
                        losses=s['losses'],
                        goals_for=s['goals_for'],
                        goals_against=s['goals_against'],
                        goal_diff=s['goals_for'] - s['goals_against'],
                        home_played=s['home_played'],
                        home_wins=s['home_wins'],
                        home_draws=s['home_draws'],
                        home_losses=s['home_losses'],
                        home_goals_for=s['home_goals_for'],
                        home_goals_against=s['home_goals_against'],
                        away_played=s['away_played'],
                        away_wins=s['away_wins'],
                        away_draws=s['away_draws'],
                        away_losses=s['away_losses'],
                        away_goals_for=s['away_goals_for'],
                        away_goals_against=s['away_goals_against'],
                    )
                    db.add(record)
                
                # 统计该轮有多少场比赛完成
                finished_count = len([m for m in round_matches if m.status and m.status.upper() == 'FINISHED'])
                total_count = len(round_matches)
                
                print(f"  {round_name} (共{total_count}场): {finished_count}场已结束")
                db.commit()
        
        print(f"\n积分榜计算完成!")
        
    except Exception as e:
        print(f"计算失败: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    calculate_standings_by_round("K1")
