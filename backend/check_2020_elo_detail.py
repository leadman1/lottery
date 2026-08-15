# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== 检查2020年team_elo_round数据 ===')

# 检查每支球队的记录数
c.execute('''
    SELECT team_name, COUNT(*) as cnt, MIN(round_number), MAX(round_number)
    FROM team_elo_round
    WHERE league_code='K1' AND season='2020'
    GROUP BY team_name
    ORDER BY team_name
''')
print('每支球队的ELO记录数:')
all_teams = []
for row in c.fetchall():
    print(f'  {row[0]}: {row[1]}条 (Round {row[2]}~{row[3]})')
    all_teams.append(row[0])

# 检查2020年最大轮次
c.execute('''
    SELECT MAX(round_number) FROM team_elo_round
    WHERE league_code='K1' AND season='2020'
''')
max_round = c.fetchone()[0]
print(f'\n2020年最大轮次: {max_round}')

# 检查该轮次的球队
c.execute('''
    SELECT team_name, elo FROM team_elo_round
    WHERE league_code='K1' AND season='2020' AND round_number=?
    ORDER BY elo DESC
''', (max_round,))
print(f'第{max_round}轮ELO排名:')
for row in c.fetchall():
    print(f'  {row[0]}: {row[1]:.1f}')

conn.close()
