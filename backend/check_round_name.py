# -*- coding: utf-8 -*-
import sqlite3

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 问题1：检查各联赛的round_name格式
print('=== 检查各联赛round_name格式 ===')
c.execute('''
    SELECT league_code, round_name, COUNT(*) as cnt
    FROM league_match
    GROUP BY league_code, round_name
    ORDER BY league_code, cnt DESC
    LIMIT 30
''')
prev_code = ''
for r in c.fetchall():
    if r[0] != prev_code:
        print()
        prev_code = r[0]
    print('  {}: {} ({}场)'.format(r[0], r[1], r[2]))

conn.close()
