# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== 检查2020年积分榜数据 ===')

# 检查表结构
c.execute('PRAGMA table_info(team_season_stats)')
print('team_season_stats表结构:')
for col in c.fetchall():
    print(f'  {col[1]}: {col[2]}')

# 检查数据
print()
c.execute('''
    SELECT team_name, points, played, wins, draws, losses
    FROM team_season_stats
    WHERE league_code="K1" AND season="2020"
    ORDER BY points DESC
''')
print('2020年积分榜:')
teams = []
for row in c.fetchall():
    print(f'  {row[0]}: {row[1]}分 {row[2]}场 {row[3]}胜 {row[4]}平 {row[5]}负')
    teams.append(row[0])

print()
print(f'共 {len(teams)} 支球队')

# 检查每支球队的ELO
print()
print('检查每支球队的ELO:')
for team in teams:
    c.execute('''
        SELECT elo FROM team_elo_round
        WHERE league_code="K1" AND season="2020" AND team_name=?
        ORDER BY round_number DESC
        LIMIT 1
    ''', (team,))
    result = c.fetchone()
    if result:
        print(f'  {team}: ELO={result[0]:.1f}')
    else:
        print(f'  {team}: 无ELO数据')

conn.close()
