# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== league_match 表结构 ===')
c.execute('PRAGMA table_info(league_match)')
for col in c.fetchall():
    print(f'  {col[1]}: {col[2]}')

print('\n=== K1数据样例 ===')
c.execute('SELECT * FROM league_match WHERE league_code=? LIMIT 1', ('K1',))
cols = [desc[0] for desc in c.description]
print('列:', cols)
row = c.fetchone()
if row:
    for i, col in enumerate(cols):
        print(f'  {col}: {row[i]}')
else:
    print('  无数据')

print('\n=== 检查前端API需要的数据 ===')
# 检查积分榜数据
c.execute('SELECT COUNT(*) FROM team_season_stats WHERE league_code=?', ('K1',))
print(f'team_season_stats K1记录: {c.fetchone()[0]}')

# 检查ELO数据
c.execute('SELECT COUNT(*) FROM team_elo_round WHERE league_code=?', ('K1',))
print(f'team_elo_round K1记录: {c.fetchone()[0]}')

conn.close()
