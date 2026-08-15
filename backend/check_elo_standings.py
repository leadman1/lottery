# -*- coding: utf-8 -*-
import sqlite3

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 检查各联赛的Elo数据
print('=== Elo数据统计 ===')
c.execute('''
    SELECT league_code, COUNT(DISTINCT team_name) as teams, COUNT(*) as records
    FROM team_elo_round 
    GROUP BY league_code 
    ORDER BY teams DESC
''')
for r in c.fetchall():
    print('  {}: {}支球队, {}条记录'.format(r[0], r[1], r[2]))

# 检查各联赛的积分榜数据
print('\n=== 积分榜数据统计 ===')
c.execute('''
    SELECT league_code, COUNT(DISTINCT team_name) as teams, COUNT(DISTINCT season) as seasons
    FROM team_season_stats 
    GROUP BY league_code 
    ORDER BY teams DESC
''')
for r in c.fetchall():
    print('  {}: {}支球队, {}个赛季'.format(r[0], r[1], r[2]))

conn.close()
