# -*- coding: utf-8 -*-
"""检查期次情况"""
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 查看所有期次及比赛数
c.execute("""
    SELECT period, COUNT(*) as cnt
    FROM matches
    WHERE period IS NOT NULL AND period != ''
    GROUP BY period
    ORDER BY period DESC
    LIMIT 10
""")
print('所有期次（按字符串降序）:')
for row in c.fetchall():
    print(f'  {row[0]}: {row[1]}场比赛')

# 检查260815期
c.execute("SELECT COUNT(*) FROM matches WHERE period = '260815' AND status = 'SCHEDULED'")
print(f'\n260815期Scheduled比赛数: {c.fetchone()[0]}')

# 检查260817期
c.execute("SELECT COUNT(*) FROM matches WHERE period = '260817'")
print(f'260817期比赛数: {c.fetchone()[0]}')

# 按数值排序查看
c.execute("""
    SELECT period, COUNT(*) as cnt
    FROM matches
    WHERE period IS NOT NULL AND period != ''
    GROUP BY period
    ORDER BY CAST(period AS INTEGER) DESC
    LIMIT 10
""")
print('\n所有期次（按数值降序）:')
for row in c.fetchall():
    print(f'  {row[0]}: {row[1]}场比赛')

conn.close()
