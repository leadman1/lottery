# -*- coding: utf-8 -*-
"""
最终全面验证德乙数据
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('德乙数据最终验证:')
print('=' * 60)

# 1. 比赛数据
print('\n【1. 比赛数据】')
c.execute('SELECT season, COUNT(*) FROM history_g2 GROUP BY season ORDER BY season')
for r in c.fetchall():
    print(f'  {r[0]}赛季: {r[1]}场')

# 2. 积分榜数据
print('\n【2. 积分榜数据】')
c.execute('SELECT season, COUNT(*) FROM team_season_stats WHERE league_code="G2" GROUP BY season ORDER BY season')
for r in c.fetchall():
    print(f'  {r[0]}赛季: {r[1]}条')

# 3. Elo数据
print('\n【3. Elo数据】')
c.execute('SELECT season, COUNT(DISTINCT round_number) FROM team_elo_round WHERE league_code="G2" GROUP BY season ORDER BY season')
for r in c.fetchall():
    print(f'  {r[0]}赛季: {r[1]}轮次')

# 4. Elo当前值
print('\n【4. Elo当前值】')
c.execute('SELECT COUNT(*) FROM team_elo_current WHERE league_code="G2"')
print(f'  共{ c.fetchone()[0] }支球队')

# 5. 2026赛季积分榜前5
print('\n【5. 2026赛季积分榜前5】')
c.execute('''
    SELECT team_name, played, wins, draws, losses, goals_for, goals_against, points 
    FROM team_season_stats 
    WHERE league_code="G2" AND season="2026" 
    ORDER BY points DESC, goal_diff DESC 
    LIMIT 5
''')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]}场 {r[2]}胜{r[3]}平{r[4]}负 进{r[5]}失{r[6]} {r[7]}分')

# 6. Elo排行前5
print('\n【6. Elo排行前5】')
c.execute('SELECT team_name, elo_rating FROM team_elo_current WHERE league_code="G2" ORDER BY elo_rating DESC LIMIT 5')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]}')

conn.close()
print('\n' + '=' * 60)
print('验证完成！')
