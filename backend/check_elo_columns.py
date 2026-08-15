# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()
c.execute('PRAGMA table_info(team_elo_round)')
print('team_elo_round列顺序:')
for i, col in enumerate(c.fetchall()):
    print(f'  {i}: {col[1]}')

c.execute('SELECT * FROM team_elo_round WHERE league_code="K1" LIMIT 1')
print('实际数据:')
row = c.fetchone()
for i, val in enumerate(row):
    print(f'  {i}: {val}')
conn.close()
