# -*- coding: utf-8 -*-
"""
检查2026赛季东区/西区数据
"""
import sqlite3
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print('2026赛季J1轮次分布:')
print('=' * 60)

c.execute('''
    SELECT round_name, round_number, COUNT(*) as cnt
    FROM history_j1
    WHERE season="2026"
    GROUP BY round_name, round_number
    ORDER BY round_number
''')
for r in c.fetchall():
    print(f'  {r[0]}: round_number={r[1]}, {r[2]}场')

conn.close()
