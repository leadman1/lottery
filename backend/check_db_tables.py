# -*- coding: utf-8 -*-
"""检查数据库表结构"""
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 列出所有表
c.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in c.fetchall()]
print('数据库表:', tables)

# 检查matches表结构
if 'matches' in tables:
    c.execute("PRAGMA table_info(matches)")
    print('\nmatches表结构:')
    for col in c.fetchall():
        print(f'  {col[1]}: {col[2]}')

# 检查league_match表结构
if 'league_match' in tables:
    c.execute("PRAGMA table_info(league_match)")
    print('\nleague_match表结构:')
    for col in c.fetchall():
        print(f'  {col[1]}: {col[2]}')

# 查看league_match数据
c.execute("SELECT COUNT(*) FROM league_match")
print(f'\nleague_match记录数: {c.fetchone()[0]}')

# 查看最近比赛
c.execute("SELECT id, home_team, away_team, match_date FROM league_match ORDER BY match_date DESC LIMIT 5")
print('\n最近比赛:')
for row in c.fetchall():
    print(f'  ID={row[0]}: {row[1]} vs {row[2]} ({row[3]})')

conn.close()
