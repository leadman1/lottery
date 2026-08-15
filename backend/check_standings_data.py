# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 检查team_season_stats表
print('=== team_season_stats 表 ===')
c.execute('SELECT COUNT(*) FROM team_season_stats WHERE league_code="K1"')
print(f'K联赛记录数: {c.fetchone()[0]}')

c.execute('SELECT COUNT(*) FROM team_season_stats WHERE league_code="KLEAGUE"')
print(f'KLEAGUE记录数: {c.fetchone()[0]}')

# 检查各赛季数据
c.execute('SELECT season, COUNT(*) FROM team_season_stats WHERE league_code IN ("K1", "KLEAGUE") GROUP BY season ORDER BY season')
print('各赛季数据:')
for row in c.fetchall():
    print(f'  {row[0]}赛季: {row[1]}条')

conn.close()
