# -*- coding: utf-8 -*-
"""
计算德乙积分榜数据
"""
import sqlite3
import sys
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = 'football_prediction_v2.db'

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print('计算德乙积分榜数据:')
print('=' * 60)

# 获取所有比赛
c.execute('''
    SELECT season, match_date, round_number, round_name,
           home_team, away_team, home_score, away_score
    FROM history_g2
    WHERE home_score IS NOT NULL AND away_score IS NOT NULL
    ORDER BY season, match_date ASC
''')
matches = c.fetchall()

print(f'比赛数: {len(matches)}')

# 存储每个赛季每轮的数据
# stats[season][team][round] = stats_dict
stats = {}

current_season = None
for match in matches:
    season, match_date, round_num, round_name, home, away, home_score, away_score = match
    
    if season != current_season:
        current_season = season
        print(f'\n处理{season}赛季...')
        if season not in stats:
            stats[season] = {}
    
    # 确保球队存在
    for team in [home, away]:
        if team not in stats[season]:
            stats[season][team] = {}
    
    # 主场球队统计
    if round_num not in stats[season][home]:
        stats[season][home][round_num] = {
            'played': 0, 'wins': 0, 'draws': 0, 'losses': 0,
            'goals_for': 0, 'goals_against': 0, 'points': 0,
            'home_played': 0, 'home_wins': 0, 'home_draws': 0, 'home_losses': 0,
            'home_goals_for': 0, 'home_goals_against': 0,
            'away_played': 0, 'away_wins': 0, 'away_draws': 0, 'away_losses': 0,
            'away_goals_for': 0, 'away_goals_against': 0
        }
    
    # 客场球队统计
    if round_num not in stats[season][away]:
        stats[season][away][round_num] = {
            'played': 0, 'wins': 0, 'draws': 0, 'losses': 0,
            'goals_for': 0, 'goals_against': 0, 'points': 0,
            'home_played': 0, 'home_wins': 0, 'home_draws': 0, 'home_losses': 0,
            'home_goals_for': 0, 'home_goals_against': 0,
            'away_played': 0, 'away_wins': 0, 'away_draws': 0, 'away_losses': 0,
            'away_goals_for': 0, 'away_goals_against': 0
        }
    
    # 更新主场球队统计
    s = stats[season][home][round_num]
    s['played'] += 1
    s['home_played'] += 1
    s['goals_for'] += home_score
    s['goals_against'] += away_score
    s['home_goals_for'] += home_score
    s['home_goals_against'] += away_score
    
    # 更新客场球队统计
    s2 = stats[season][away][round_num]
    s2['played'] += 1
    s2['away_played'] += 1
    s2['goals_for'] += away_score
    s2['goals_against'] += home_score
    s2['away_goals_for'] += away_score
    s2['away_goals_against'] += home_score
    
    # 判断胜负平
    if home_score > away_score:
        s['wins'] += 1
        s['home_wins'] += 1
        s['points'] += 3
        s2['losses'] += 1
        s2['away_losses'] += 1
    elif home_score < away_score:
        s['losses'] += 1
        s['home_losses'] += 1
        s2['wins'] += 1
        s2['away_wins'] += 1
        s2['points'] += 3
    else:
        s['draws'] += 1
        s['home_draws'] += 1
        s['points'] += 1
        s2['draws'] += 1
        s2['away_draws'] += 1
        s2['points'] += 1

# 插入数据库
print('\n插入积分榜数据...')

# 先清空旧数据
c.execute('DELETE FROM team_season_stats WHERE league_code IN ("G2", "BUNDESLIGA2")')

total = 0
for season in sorted(stats.keys()):
    for team in stats[season]:
        for round_num in stats[season][team]:
            s = stats[season][team][round_num]
            goal_diff = s['goals_for'] - s['goals_against']
            
            for code in ['G2', 'BUNDESLIGA2']:
                c.execute('''
                    INSERT INTO team_season_stats (
                        league_code, season, round_number, team_name,
                        played, wins, draws, losses,
                        goals_for, goals_against, goal_diff, points,
                        home_played, home_wins, home_draws, home_losses, home_goals_for, home_goals_against,
                        away_played, away_wins, away_draws, away_losses, away_goals_for, away_goals_against
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (code, season, round_num, team,
                      s['played'], s['wins'], s['draws'], s['losses'],
                      s['goals_for'], s['goals_against'], goal_diff, s['points'],
                      s['home_played'], s['home_wins'], s['home_draws'], s['home_losses'], s['home_goals_for'], s['home_goals_against'],
                      s['away_played'], s['away_wins'], s['away_draws'], s['away_losses'], s['away_goals_for'], s['away_goals_against']))
                total += 1

conn.commit()

# 验证
print(f'\n插入 {total} 条积分榜数据')

c.execute('SELECT COUNT(*) FROM team_season_stats WHERE league_code="G2"')
print(f'team_season_stats G2: {c.fetchone()[0]}条')

# 显示2026赛季最终积分榜
print('\n2026赛季最终积分榜前5:')
c.execute('''
    SELECT team_name, played, wins, draws, losses, goals_for, goals_against, points
    FROM team_season_stats
    WHERE league_code="G2" AND season="2026" AND round_number=(
        SELECT MAX(round_number) FROM team_season_stats WHERE league_code="G2" AND season="2026"
    )
    ORDER BY points DESC, goal_diff DESC
    LIMIT 5
''')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]}场 {r[2]}胜{r[3]}平{r[4]}负 进{r[5]}失{r[6]} {r[7]}分')

conn.close()

print('\n' + '=' * 60)
print('积分榜计算完成！')
print('=' * 60)
