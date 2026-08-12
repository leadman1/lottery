# -*- coding: utf-8 -*-
"""重新计算K联赛积分榜（包含所有轮次）"""
import os
import sys
import re
from datetime import datetime
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models.league_data_models import LeagueMatch, TeamSeasonStats
from sqlalchemy import text

def extract_round_number(round_name):
    """从轮次名称提取数字，返回唯一标识符"""
    if not round_name:
        return None
    
    # 常规赛: "第1轮", "第2轮" 等 -> 直接返回 1, 2, 3...
    match = re.match(r'^第(\d+)轮$', str(round_name))
    if match:
        return int(match.group(1))
    
    # 季后赛格式 (K联赛的实际编号):
    # "冠军组第1轮" -> 101
    # "保级组第1轮" -> 201
    # "升降级附加赛第1回合" -> 301
    
    # 匹配 "XXX组第X轮" 格式
    group_match = re.match(r'^(.+组)第(\d+)轮$', str(round_name))
    if group_match:
        prefix = group_match.group(1)
        num = int(group_match.group(2))
        if '冠军' in prefix:
            return 100 + num  # 冠军组: 101, 102, ...
        elif '保级' in prefix:
            return 200 + num  # 保级组: 201, 202, ...
    
    # 匹配 "XXX附加赛第X回合" 格式
    playoff_match = re.match(r'^(.+)附加赛第(\d+)回合$', str(round_name))
    if playoff_match:
        num = int(playoff_match.group(2))
        return 300 + num  # 升降级附加赛: 301, 302, ...
    
    return None

def calculate_standings_by_round(league_code: str):
    """计算每轮积分榜（包含所有比赛）"""
    db = SessionLocal()
    
    try:
        print(f"开始计算 {league_code} 联赛积分榜...")
        
        # 清空该联赛的积分榜数据
        print("清空旧的积分榜数据...")
        db.query(TeamSeasonStats).filter(
            TeamSeasonStats.league_code == league_code
        ).delete()
        db.commit()
        
        # 获取所有赛季
        seasons_data = db.execute(text(
            f"SELECT DISTINCT season FROM league_match WHERE league_code='{league_code}' ORDER BY season"
        )).fetchall()
        seasons = [s[0] for s in seasons_data]
        
        print(f"发现 {len(seasons)} 个赛季: {seasons}")
        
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
            
            # 按轮次分组（只处理有有效轮次编号的比赛）
            rounds_data = {}
            for match in all_matches:
                round_name = match.round_name or ''
                round_num = extract_round_number(round_name)
                
                if round_num is not None:
                    if round_num not in rounds_data:
                        rounds_data[round_num] = {
                            'matches': [],
                            'display_name': round_name
                        }
                    rounds_data[round_num]['matches'].append(match)
            
            # 按轮次数字排序
            sorted_rounds = sorted(rounds_data.keys())
            
            print(f"  发现 {len(sorted_rounds)} 轮比赛")
            
            if not sorted_rounds:
                continue
            
            # 初始化球队统计（跨轮次累计）
            teams = set()
            for round_num in sorted_rounds:
                for m in rounds_data[round_num]['matches']:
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
            for round_num in sorted_rounds:
                round_info = rounds_data[round_num]
                round_matches = round_info['matches']
                display_name = round_info['display_name']
                
                # 处理该轮比赛
                for match in round_matches:
                    home, away = match.home_team, match.away_team
                    hs, as_ = match.home_score or 0, match.away_score or 0
                    
                    stats[home]['played'] += 1
                    stats[away]['played'] += 1
                    stats[home]['goals_for'] += hs
                    stats[home]['goals_against'] += as_
                    stats[away]['goals_for'] += as_
                    stats[away]['goals_against'] += hs
                    
                    stats[home]['home_played'] += 1
                    stats[home]['home_goals_for'] += hs
                    stats[home]['home_goals_against'] += as_
                    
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
                
                # 保存该轮积分榜
                for pos, (team_name, s) in enumerate(sorted_teams, 1):
                    record = TeamSeasonStats(
                        league_code=league_code,
                        season=season,
                        round_number=round_num,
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
                
                print(f"  {display_name} ({len(round_matches)}场)")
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
