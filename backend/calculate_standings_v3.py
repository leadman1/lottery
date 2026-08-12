# -*- coding: utf-8 -*-
"""重新计算K联赛积分榜（包含所有轮次）"""
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models.league_data_models import LeagueMatch, TeamSeasonStats
from sqlalchemy import text

def get_round_priority(round_name):
    """根据轮次名称返回优先级，用于排序"""
    if not round_name:
        return (0, 0, 0)
    
    name_bytes = round_name.encode('utf-8') if isinstance(round_name, str) else round_name
    
    # 常规赛: 第1轮 - 第33轮 -> (1, 1-33, 0)
    if name_bytes.startswith(b'\xe7\xac\xac'):  # '第' in UTF-8
        # 提取数字
        import re
        match = re.search(b'\xe7\xac\xac(\d+)\xe8\xbd\xae', name_bytes)
        if match:
            num = int(match.group(1))
            return (1, num, 0)  # 常规赛优先
    
    # 保级附加赛: (2, 1-5, 0)
    if b'\xe4\xbf\x9d\xe7\xba\xa7\xe9\x99\x84\xe5\x8a\xa0\xe8\xb5\x9b' in name_bytes:  # '保级附加赛'
        import re
        match = re.search(b'\xe9\x99\x84\xe5\x8a\xa0\xe8\xb5\x9b(\d+)\xe8\xbd\xae', name_bytes)
        if match:
            num = int(match.group(1))
            return (2, num, 0)
    
    # 争冠附加赛: (3, 1-5, 0)
    if b'\xe4\xba\x89\xe5\x86\xa0\xe9\x99\x84\xe5\x8a\xa0\xe8\xb5\x9b' in name_bytes:  # '争冠附加赛'
        import re
        match = re.search(b'\xe9\x99\x84\xe5\x8a\xa0\xe8\xb5\x9b(\d+)\xe8\xbd\xae', name_bytes)
        if match:
            num = int(match.group(1))
            return (3, num, 0)
    
    # 冠亚军决赛: (4, 1-2, 0)
    if b'\xe5\x86\xa0\xe4\xba\x9c\xe5\x86\x9c\xe5\x86\x85\xe5\x86\xb1' in name_bytes:  # '冠亚军决赛'
        import re
        match = re.search(b'\xe7\xbb\x88\xe5\x86\xa0(\d+)\xe8\xbd\xae', name_bytes)
        if match:
            num = int(match.group(1))
            return (4, num, 0)
    
    return (0, 0, 0)

def calculate_standings_by_round(league_code: str):
    """计算每轮积分榜（包含所有比赛）"""
    db = SessionLocal()
    
    try:
        print(f"开始计算 {league_code} 联赛积分榜...")
        
        # 清空该联赛的积分榜数据
        db.query(TeamSeasonStats).filter(
            TeamSeasonStats.league_code == league_code
        ).delete()
        db.commit()
        
        # 获取所有赛季
        seasons_data = db.execute(text(
            f"SELECT DISTINCT season FROM league_match WHERE league_code='{league_code}' ORDER BY season"
        )).fetchall()
        seasons = [s[0] for s in seasons_data]
        
        for season in seasons:
            print(f"\n处理赛季: {season}")
            
            # 获取该赛季所有已完成比赛
            all_matches = db.query(LeagueMatch).filter(
                LeagueMatch.league_code == league_code,
                LeagueMatch.season == season,
                LeagueMatch.status == 'finished',
                LeagueMatch.home_score.isnot(None)
            ).order_by(
                LeagueMatch.round_name,
                LeagueMatch.match_date
            ).all()
            
            if not all_matches:
                continue
            
            # 按轮次分组
            rounds_data = {}
            for match in all_matches:
                round_name = match.round_name or ''
                if round_name not in rounds_data:
                    rounds_data[round_name] = []
                rounds_data[round_name].append(match)
            
            # 按优先级排序
            sorted_rounds = sorted(rounds_data.keys(), key=get_round_priority)
            
            print(f"  发现 {len(sorted_rounds)} 轮比赛")
            
            # 初始化球队统计
            teams = set()
            for round_name in sorted_rounds:
                for m in rounds_data[round_name]:
                    teams.add(m.home_team)
                    teams.add(m.away_team)
            teams = sorted(list(teams))
            print(f"  球队数: {len(teams)}")
            
            stats = {team: {
                'points': 0, 'played': 0, 'wins': 0, 'draws': 0, 'losses': 0,
                'goals_for': 0, 'goals_against': 0,
            } for team in teams}
            
            # 按轮次处理
            for round_idx, round_name in enumerate(sorted_rounds, 1):
                round_matches = rounds_data[round_name]
                
                for match in round_matches:
                    home, away = match.home_team, match.away_team
                    hs, as_ = match.home_score or 0, match.away_score or 0
                    
                    stats[home]['played'] += 1
                    stats[away]['played'] += 1
                    stats[home]['goals_for'] += hs
                    stats[home]['goals_against'] += as_
                    stats[away]['goals_for'] += as_
                    stats[away]['goals_against'] += hs
                    
                    if hs > as_:
                        stats[home]['wins'] += 1
                        stats[home]['points'] += 3
                        stats[away]['losses'] += 1
                    elif hs < as_:
                        stats[away]['wins'] += 1
                        stats[away']['points'] += 3
                        stats[home]['losses'] += 1
                    else:
                        stats[home]['draws'] += 1
                        stats[home]['points'] += 1
                        stats[away]['draws'] += 1
                        stats[away']['points'] += 1
                
                # 计算排名
                sorted_teams = sorted(stats.items(), key=lambda x: (
                    x[1]['points'],
                    x[1]['goals_for'] - x[1]['goals_against'],
                    x[1]['goals_for']
                ), reverse=True)
                
                # 保存
                for pos, (team_name, s) in enumerate(sorted_teams, 1):
                    record = TeamSeasonStats(
                        league_code=league_code,
                        season=season,
                        round_number=round_idx,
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
                    )
                    db.add(record)
                
                print(f"  {round_name} ({len(round_matches)}场)")
                db.commit()
        
        print(f"\n积分榜计算完成!")
        
    except Exception as e:
        print(f"失败: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    calculate_standings_by_round("K1")
