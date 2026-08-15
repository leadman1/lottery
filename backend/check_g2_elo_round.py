# -*- coding: utf-8 -*-
"""
检查G2 Elo数据的round_number
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 检查2026赛季Elo轮次分布
c.execute('SELECT round_number, COUNT(*) FROM team_elo_round WHERE league_code="G2" AND season="2026" GROUP BY round_number ORDER BY round_number LIMIT 10')
print('2026赛季Elo round_number分布（前10）:')
for r in c.fetchall():
    print(f'  round_number={r[0]}, {r[1]}条')

# 检查升级附加赛
print()
print('检查附加赛:')
c.execute('SELECT round_name, round_number FROM history_g2 WHERE season="2026" AND round_name LIKE "%附加赛%" LIMIT 5')
for r in c.fetchall():
    print(f'  {r[0]}: round_number={r[1]}')

conn.close()
