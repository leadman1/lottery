# -*- coding: utf-8 -*-
"""检查predictions表球队名称数据"""
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 检查球队名称为空的记录数
c.execute('SELECT COUNT(*) FROM predictions WHERE home_team IS NULL OR home_team = ""')
print('球队名称为空的记录数:', c.fetchone()[0])

# 检查有球队名称的记录数
c.execute('SELECT COUNT(*) FROM predictions WHERE home_team IS NOT NULL AND home_team != ""')
print('有球队名称的记录数:', c.fetchone()[0])

# 按时间查看记录
c.execute('''
    SELECT date(created_at), COUNT(*) 
    FROM predictions 
    GROUP BY date(created_at) 
    ORDER BY created_at DESC
    LIMIT 10
''')
print('\n按日期统计:')
for row in c.fetchall():
    print('  %s: %d条' % (row[0], row[1]))

# 查看最近创建且有球队名称的记录
c.execute('''
    SELECT id, home_team, away_team, created_at
    FROM predictions
    WHERE home_team IS NOT NULL AND home_team != ""
    ORDER BY created_at DESC
    LIMIT 5
''')
print('\n最近有球队名称的记录:')
for row in c.fetchall():
    print('  ID=%d: %s vs %s | %s' % (row[0], row[1], row[2], row[3]))

# 查看最近创建且没有球队名称的记录
c.execute('''
    SELECT id, home_team, away_team, created_at
    FROM predictions
    WHERE home_team IS NULL OR home_team = ""
    ORDER BY created_at DESC
    LIMIT 5
''')
print('\n最近没有球队名称的记录:')
for row in c.fetchall():
    print('  ID=%d: %s vs %s | %s' % (row[0], row[1], row[2], row[3]))

conn.close()
