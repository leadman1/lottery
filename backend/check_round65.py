# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== 检查2020年第65轮ELO ===')

# 检查第65轮所有球队
c.execute('''
    SELECT team_name, elo FROM team_elo_round
    WHERE league_code='K1' AND season='2020' AND round_number=65
    ORDER BY elo DESC
''')
print('第65轮所有球队:')
teams = []
for row in c.fetchall():
    print(f'  {row[0]}: {row[1]:.1f}')
    teams.append(row[0])
print(f'共 {len(teams)} 支球队')

# 检查team_elo_round表2020年的轮次分布
print()
print('=== 2020年轮次分布 ===')
c.execute('''
    SELECT round_number, COUNT(*) as cnt
    FROM team_elo_round
    WHERE league_code='K1' AND season='2020'
    GROUP BY round_number
    ORDER BY round_number
''')
print('每轮球队数:')
for row in c.fetchall():
    print(f'  Round {row[0]}: {row[1]}支球队')

conn.close()
