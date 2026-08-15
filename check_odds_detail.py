# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

# 检查K联赛原始数据库的odds表
print('=== 检查 kleague.db 的 odds 表 ===')
conn = sqlite3.connect('database/K联赛/kleague.db')
c = conn.cursor()
c.execute("PRAGMA table_info(odds)")
print('odds表结构:')
for col in c.fetchall():
    print(f'  {col}')
print()
c.execute("SELECT * FROM odds LIMIT 2")
cols = [d[0] for d in c.description]
print(f'示例数据字段: {cols}')
for row in c.fetchall():
    print(row)
conn.close()

print()
print('=== 检查 kleague.db 的 matches 表 ===')
conn = sqlite3.connect('database/K联赛/kleague.db')
c = conn.cursor()
c.execute("PRAGMA table_info(matches)")
print('matches表结构:')
for col in c.fetchall():
    print(f'  {col}')
print()
# 检查一条有赔率数据的比赛
c.execute("""
    SELECT m.*, o.home_win, o.draw, o.away_win, o.handicap
    FROM matches m
    LEFT JOIN odds o ON m.id = o.match_id
    WHERE o.id IS NOT NULL
    LIMIT 1
""")
cols = [d[0] for d in c.description]
print(f'示例数据字段: {cols}')
row = c.fetchone()
if row:
    for i, col in enumerate(cols):
        print(f'  {col}: {row[i]}')
conn.close()

print()
print('=== 检查 history.db 的 matches 表 ===')
conn = sqlite3.connect('database/K联赛/history.db')
c = conn.cursor()
c.execute("PRAGMA table_info(matches)")
print('matches表结构:')
for col in c.fetchall():
    print(f'  {col}')
print()
c.execute("SELECT * FROM matches LIMIT 1")
cols = [d[0] for d in c.description]
print(f'示例数据字段: {cols}')
row = c.fetchone()
if row:
    for i, col in enumerate(cols):
        if row[i] is not None:
            print(f'  {col}: {row[i]}')
conn.close()

print()
print('=== 检查已有多少场比赛有亚盘数据 ===')
conn = sqlite3.connect('database/K联赛/history.db')
c = conn.cursor()
c.execute("""
    SELECT COUNT(*) FROM matches 
    WHERE ah_handicap IS NOT NULL AND ah_home_odds IS NOT NULL
""")
print(f'有亚盘数据的比赛: {c.fetchone()[0]}条 / 3809条')
conn.close()
