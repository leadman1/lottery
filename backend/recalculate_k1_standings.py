# -*- coding: utf-8 -*-
"""
重新计算K1联赛积分榜（按轮次）
"""
import sqlite3
import os
import sys
import re
from collections import defaultdict

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

def extract_round_number(round_str):
    """从 '第1轮' 提取数字 1"""
    if not round_str:
        return None
    match = re.search(r'\d+', str(round_str))
    return int(match.group()) if match else None

def calculate_standings():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    print("=" * 70)
    print("重新计算K1联赛积分榜")
    print("=" * 70)
    
    # 1. 清空K1联赛旧数据
    print("\n【1. 清空K1联赛旧数据】")
    c.execute("DELETE FROM team_season_stats WHERE league_code='K1'")
    deleted = c.rowcount
    print(f"   删除 {deleted} 条旧记录")
    
    # 2. 获取所有K1联赛比赛
    print("\n【2. 获取比赛数据】")
    c.execute('''
        SELECT id, season, match_date, round_number, home_team, away_team, home_score, away_score
        FROM history_kleague
        WHERE home_score IS NOT NULL AND away_score IS NOT NULL
        ORDER BY season, match_date
    ''')
    all_matches = c.fetchall()
    print(f"   总比赛数: {len(all_matches)}")
    
    # 3. 按赛季分组
    seasons = defaultdict(list)
    for m in all_matches:
        seasons[m[1]].append(m)
    
    # 4. 处理每个赛季
    total_inserted = 0
    for season, matches in sorted(seasons.items()):
        print(f"\n【处理 {season} 赛季】")
        
        # 按轮次组织比赛
        round_matches = defaultdict(list)
        for m in matches:
            round_num = extract_round_number(m[3])
            if round_num:
                round_matches[round_num].append(m)
        
        # 累积球队统计
        team_cumulative = {}  # team_name -> cumulative stats
        
        for round_num in sorted(round_matches.keys()):
            round_m = round_matches[round_num]
            
            # 处理本轮比赛，更新累积统计
            for match in round_m:
                home_team = match[4]
                away_team = match[5]
                home_score = match[6]
                away_score = match[7]
                
                # 初始化球队（如果不存在）
                for team in [home_team, away_team]:
                    if team not in team_cumulative:
                        team_cumulative[team] = {
                            'played': 0, 'wins': 0, 'draws': 0, 'losses': 0,
                            'goals_for': 0, 'goals_against': 0, 'points': 0
                        }
                
                # 更新主队
                stats = team_cumulative[home_team]
                stats['played'] += 1
                stats['goals_for'] += home_score
                stats['goals_against'] += away_score
                if home_score > away_score:
                    stats['wins'] += 1
                    stats['points'] += 3
                elif home_score == away_score:
                    stats['draws'] += 1
                    stats['points'] += 1
                else:
                    stats['losses'] += 1
                
                # 更新客队
                stats = team_cumulative[away_team]
                stats['played'] += 1
                stats['goals_for'] += away_score
                stats['goals_against'] += home_score
                if away_score > home_score:
                    stats['wins'] += 1
                    stats['points'] += 3
                elif home_score == away_score:
                    stats['draws'] += 1
                    stats['points'] += 1
                else:
                    stats['losses'] += 1
            
            # 生成积分榜
            sorted_teams = sorted(team_cumulative.items(), 
                                  key=lambda x: (-x[1]['points'], 
                                               -(x[1]['goals_for'] - x[1]['goals_against']), 
                                               -x[1]['goals_for']))
            
            for position, (team_name, stats) in enumerate(sorted_teams, 1):
                c.execute('''
                    INSERT INTO team_season_stats (
                        season, round_number, position, team_name, played, wins, draws, losses,
                        goals_for, goals_against, goal_diff, points, league_code
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'K1')
                ''', (
                    season, round_num, position, team_name,
                    stats['played'], stats['wins'], stats['draws'], stats['losses'],
                    stats['goals_for'], stats['goals_against'], 
                    stats['goals_for'] - stats['goals_against'],
                    stats['points']
                ))
                total_inserted += 1
    
    conn.commit()
    print(f"\n   插入 {total_inserted} 条记录")
    
    # 5. 验证结果
    print("\n【3. 验证结果】")
    print("2020赛季第1轮积分榜:")
    c.execute('''
        SELECT position, team_name, played, wins, draws, losses, points
        FROM team_season_stats
        WHERE league_code='K1' AND season='2020' AND round_number=1
        ORDER BY position
        LIMIT 6
    ''')
    for r in c.fetchall():
        print(f"   #{r[0]} {r[1]}: {r[2]}场 {r[3]}胜{r[4]}平{r[5]}负 {r[6]}分")
    
    print("\n2020赛季第2轮积分榜:")
    c.execute('''
        SELECT position, team_name, played, wins, draws, losses, points
        FROM team_season_stats
        WHERE league_code='K1' AND season='2020' AND round_number=2
        ORDER BY position
        LIMIT 6
    ''')
    for r in c.fetchall():
        print(f"   #{r[0]} {r[1]}: {r[2]}场 {r[3]}胜{r[4]}平{r[5]}负 {r[6]}分")
    
    print("\n2020赛季最终积分榜 (最后轮):")
    c.execute('''
        SELECT MAX(round_number) FROM team_season_stats WHERE league_code='K1' AND season='2020'
    ''')
    last_round = c.fetchone()[0]
    c.execute('''
        SELECT position, team_name, played, wins, draws, losses, points
        FROM team_season_stats
        WHERE league_code='K1' AND season='2020' AND round_number=?
        ORDER BY position
        LIMIT 5
    ''', (last_round,))
    for r in c.fetchall():
        print(f"   #{r[0]} {r[1]}: {r[2]}场 {r[3]}胜{r[4]}平{r[5]}负 {r[6]}分")
    
    conn.close()
    print("\n" + "=" * 70)
    print("积分榜计算完成！")
    print("=" * 70)

if __name__ == '__main__':
    calculate_standings()
