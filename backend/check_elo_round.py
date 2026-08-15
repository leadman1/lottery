# -*- coding: utf-8 -*-
"""
检查team_elo_round表结构
"""
import sqlite3
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print('team_elo_round 表结构:')
c.execute('PRAGMA table_info(team_elo_round)')
for r in c.fetchall():
    print(f'  {r}')

print()
print('team_elo_round J1 2020样本:')
c.execute('SELECT * FROM team_elo_round WHERE league_code="J1" AND season="2020" LIMIT 2')
for r in c.fetchall():
    print(f'  {r}')

conn.close()
