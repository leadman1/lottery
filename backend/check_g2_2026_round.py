# -*- coding: utf-8 -*-
"""
检查G2 2026赛季轮次
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 检查2026赛季轮次分布
c.execute('SELECT round_name, round_number, COUNT(*) FROM history_g2 WHERE season="2026" GROUP BY round_name, round_number ORDER BY round_number LIMIT 20')
print('2026赛季轮次分布（前20）:')
for r in c.fetchall():
    print(f'  {r[0]}: round_number={r[1]}, {r[2]}场')

conn.close()
