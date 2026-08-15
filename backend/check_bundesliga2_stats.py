# -*- coding: utf-8 -*-
"""
检查BUNDESLIGA2积分榜数据
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('检查BUNDESLIGA2积分榜:')
print('=' * 60)

# 检查round_number分布
print('\n【1. round_number分布】')
c.execute('SELECT season, MIN(round_number), MAX(round_number), COUNT(DISTINCT round_number) FROM team_season_stats WHERE league_code="BUNDESLIGA2" GROUP BY season ORDER BY season')
for r in c.fetchall():
    print(f'  {r[0]}: 最小={r[1]}, 最大={r[2]}, 不同轮次={r[3]}')

# 检查2026赛季数据
print('\n【2. 2026赛季数据】')
c.execute('SELECT COUNT(*), MIN(round_number), MAX(round_number) FROM team_season_stats WHERE league_code="BUNDESLIGA2" AND season="2026"')
r = c.fetchone()
print(f'  总数: {r[0]}, 最小轮次: {r[1]}, 最大轮次: {r[2]}')

# 检查轮次36的数据
print('\n【3. 轮次36数据】')
c.execute('SELECT team_name, played, points FROM team_season_stats WHERE league_code="BUNDESLIGA2" AND season="2026" AND round_number=36 ORDER BY points DESC LIMIT 5')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]}场 {r[2]}分')

# 检查是否有position字段
print('\n【4. 检查表结构】')
c.execute('PRAGMA table_info(team_season_stats)')
for r in c.fetchall():
    print(f'  {r[1]}: {r[2]}')

conn.close()
