# -*- coding: utf-8 -*-
"""检查predictions表数据"""
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 检查predictions表中的数据
c.execute('SELECT COUNT(*) FROM predictions')
print('predictions表总记录数:', c.fetchone()[0])

# 检查有多少有实际赛果的记录
c.execute('SELECT COUNT(*) FROM predictions WHERE is_correct IS NOT NULL')
print('已标记命中/未中的记录数:', c.fetchone()[0])

# 检查最近10条预测记录
c.execute('''
    SELECT id, match_id, home_team, away_team, recommendation, 
           is_correct, created_at 
    FROM predictions 
    ORDER BY created_at DESC 
    LIMIT 10
''')
print('\n最近预测记录:')
for row in c.fetchall():
    correct_str = '命中' if row[5] else ('未中' if row[5] == False else '未标记')
    print('  ID=%d: %s vs %s | 推荐=%s | %s' % (row[0], row[2], row[3], row[4], correct_str))

conn.close()
