# -*- coding: utf-8 -*-
"""
检查history_bundesliga2表
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('检查history_bundesliga2表:')
print('=' * 60)

# 检查表是否存在
c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='history_bundesliga2'")
if c.fetchone():
    print('表存在')
    
    # 检查数据
    c.execute('SELECT COUNT(*) FROM history_bundesliga2')
    print(f'总记录数: {c.fetchone()[0]}')
    
    # 赛季分布
    c.execute('SELECT season, COUNT(*) FROM history_bundesliga2 GROUP BY season ORDER BY season')
    rows = c.fetchall()
    print(f'赛季数: {len(rows)}')
    for r in rows[:10]:
        print(f'  {r[0]}: {r[1]}场')
else:
    print('表不存在')

# 检查history_g2
print()
print('检查history_g2表:')
c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='history_g2'")
if c.fetchone():
    c.execute('SELECT COUNT(*) FROM history_g2')
    print(f'总记录数: {c.fetchone()[0]}')
    
    # 赛季分布
    c.execute('SELECT season, COUNT(*) FROM history_g2 GROUP BY season ORDER BY season')
    rows = c.fetchall()
    print(f'赛季数: {len(rows)}')
    for r in rows[:10]:
        print(f'  {r[0]}: {r[1]}场')
else:
    print('表不存在')

conn.close()
