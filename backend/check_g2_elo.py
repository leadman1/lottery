# -*- coding: utf-8 -*-
"""
检查G2 Elo数据
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('检查G2 Elo数据:')
print()

# 检查team_elo_round
c.execute('SELECT COUNT(*) FROM team_elo_round WHERE league_code="G2"')
print(f'team_elo_round G2: {c.fetchone()[0]}条')

# 检查2026赛季最后轮次
c.execute('SELECT MAX(round_number) FROM team_elo_round WHERE league_code="G2" AND season="2026"')
max_round = c.fetchone()[0]
print(f'2026赛季最大轮次: {max_round}')

# 检查该轮次的Elo数据
c.execute('SELECT team_name, elo FROM team_elo_round WHERE league_code="G2" AND season="2026" AND round_number=? ORDER BY elo DESC LIMIT 5', (max_round,))
print(f'2026赛季第{max_round}轮Elo前5:')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]}')

# 检查team_elo_current
print()
print('team_elo_current:')
c.execute('SELECT league_code, COUNT(*) FROM team_elo_current GROUP BY league_code ORDER BY league_code')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]}条')

conn.close()
