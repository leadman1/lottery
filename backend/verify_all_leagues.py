# -*- coding: utf-8 -*-
import sqlite3

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 检查Elo数据
print('=== Elo数据统计 ===')
c.execute('''
    SELECT league_code, COUNT(DISTINCT team_name) as teams, COUNT(*) as records
    FROM team_elo_round 
    GROUP BY league_code 
    ORDER BY teams DESC
''')
for r in c.fetchall():
    print('  {}: {}支球队, {}条记录'.format(r[0], r[1], r[2]))

# 检查积分榜数据
print('\n=== 积分榜数据统计 ===')
c.execute('''
    SELECT league_code, COUNT(DISTINCT team_name) as teams, COUNT(DISTINCT season) as seasons
    FROM team_season_stats 
    GROUP BY league_code 
    ORDER BY teams DESC
''')
for r in c.fetchall():
    print('  {}: {}支球队, {}个赛季'.format(r[0], r[1], r[2]))

# 测试API
print('\n=== 测试Elo排行API ===')
import requests
for league in ['EPL', 'BUNDESLIGA', 'SERIEA', 'LALIGA']:
    r = requests.get('http://localhost:8000/api/league/{}/elo/ranking?limit=3'.format(league))
    data = r.json()
    if data.get('code') == 0:
        rankings = data.get('data', {}).get('rankings', [])
        if rankings:
            print('  {}: 第1名={}, Elo={}'.format(league, rankings[0].get('team_name'), rankings[0].get('elo_rating')))

conn.close()
