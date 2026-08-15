# -*- coding: utf-8 -*-
import requests

# 测试联赛列表API
r = requests.get('http://localhost:8000/api/league/leagues')
data = r.json()
if data.get('code') == 0:
    leagues = data.get('data', {}).get('leagues', [])
    print('=== 联赛列表 ===')
    for l in leagues:
        print('  {}: {}'.format(l.get('league_code'), l.get('league_name')))

# 测试德甲Elo排行
print('\n=== 德甲Elo排行 ===')
r2 = requests.get('http://localhost:8000/api/league/BUNDESLIGA/elo/ranking?limit=5')
data2 = r2.json()
if data2.get('code') == 0:
    rankings = data2.get('data', {}).get('rankings', [])
    season = data2.get('data', {}).get('season')
    print('赛季: {}'.format(season))
    for t in rankings:
        print('  {}. {} - Elo:{}'.format(t.get('rank'), t.get('team_name'), t.get('elo_rating')))

# 测试K1联赛列表
print('\n=== K1联赛列表 ===')
r3 = requests.get('http://localhost:8000/api/league/K1/seasons')
data3 = r3.json()
if data3.get('code') == 0:
    seasons = data3.get('data', {}).get('seasons', [])
    print('赛季: {}'.format([s.get('season') for s in seasons[:5]]))

# 测试K1 Elo排行
print('\n=== K1 Elo排行 ===')
r4 = requests.get('http://localhost:8000/api/league/K1/elo/ranking?limit=5')
data4 = r4.json()
if data4.get('code') == 0:
    rankings = data4.get('data', {}).get('rankings', [])
    for t in rankings:
        print('  {}. {} - Elo:{}'.format(t.get('rank'), t.get('team_name'), t.get('elo_rating')))
