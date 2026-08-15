# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== 检查数据分布 ===')

# 检查history_kleague表
print('\n【1. history_kleague 表】')
c.execute('SELECT COUNT(*) FROM history_kleague')
print(f'总比赛数: {c.fetchone()[0]}')

c.execute('SELECT league_code, COUNT(*) FROM history_kleague GROUP BY league_code')
for row in c.fetchall():
    print(f'  {row[0]}: {row[1]}场')

# 检查league_match表
print('\n【2. league_match 表】')
c.execute('SELECT league_code, COUNT(*) FROM league_match GROUP BY league_code')
for row in c.fetchall():
    print(f'  {row[0]}: {row[1]}场')

# 检查league_season表
print('\n【3. league_season 表】')
c.execute('SELECT league_code, season, is_current FROM league_season ORDER BY league_code, season')
for row in c.fetchall():
    print(f'  {row[0]}: {row[1]}赛季 (当前: {row[2]})')

# 检查前端使用的是哪个表
print('\n【4. 前端页面数据来源】')
print('  联赛数据页面使用 /api/league/K1/2026/standings')
print('  该API从 team_season_stats 和 team_elo_round 表读取数据')

# 展示如何同步数据
print('\n【解决方案】')
print('  导入数据到 history_kleague')
print('  但页面需要从以下表读取:')
print('  1. league_season - 赛季信息')
print('  2. league_match - 比赛数据')
print('  3. team_season_stats - 积分榜')
print('  4. team_elo_round - ELO历史')

conn.close()
