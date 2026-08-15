# -*- coding: utf-8 -*-
"""
检查BUNDESLIGA2数据问题
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('检查BUNDESLIGA2数据:')
print('=' * 60)

# 1. league_season中的BUNDESLIGA2
print('\n【1. league_season BUNDESLIGA2】')
c.execute('SELECT season, league_name FROM league_season WHERE league_code="BUNDESLIGA2" ORDER BY season')
rows = c.fetchall()
print(f'赛季数: {len(rows)}')
for r in rows[:10]:
    print(f'  {r[0]}: {r[1]}')

# 2. 检查BUNDESLIGA2相关的历史表
print('\n【2. BUNDESLIGA2相关历史表】')
c.execute("SELECT name FROM sqlite_master WHERE type='table' AND (name LIKE '%bundesliga%' OR name LIKE '%BUNDES%')")
for r in c.fetchall():
    print(f'  {r[0]}')

# 3. team_season_stats中的BUNDESLIGA2
print('\n【3. team_season_stats BUNDESLIGA2】')
c.execute('SELECT season, COUNT(*) FROM team_season_stats WHERE league_code="BUNDESLIGA2" GROUP BY season ORDER BY season')
rows = c.fetchall()
print(f'赛季数: {len(rows)}')
for r in rows[:10]:
    print(f'  {r[0]}: {r[1]}条')

# 4. team_elo_current中的BUNDESLIGA2
print('\n【4. team_elo_current BUNDESLIGA2】')
c.execute('SELECT COUNT(*) FROM team_elo_current WHERE league_code="BUNDESLIGA2"')
print(f'记录数: {c.fetchone()[0]}')

# 5. G2数据
print('\n【5. G2数据对比】')
c.execute('SELECT COUNT(*) FROM team_elo_current WHERE league_code="G2"')
print(f'team_elo_current G2: {c.fetchone()[0]}')

conn.close()
