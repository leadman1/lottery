# -*- coding: utf-8 -*-
"""
验证BUNDESLIGA2 API
"""
import requests
import sys

sys.stdout.reconfigure(encoding='utf-8')

print('验证BUNDESLIGA2 API:')
print('=' * 60)

# 1. 联赛信息
print('\n【1. 联赛信息】')
r = requests.get('http://localhost:8000/api/league/BUNDESLIGA2', timeout=5)
data = r.json()
print(f'状态: {r.status_code}, Code: {data.get("code")}')
if data.get('code') == 0:
    print(f'联赛: {data.get("data", {}).get("league_name")}')

# 2. 赛季列表
print('\n【2. 赛季列表】')
r = requests.get('http://localhost:8000/api/league/BUNDESLIGA2/seasons', timeout=5)
data = r.json()
print(f'状态: {r.status_code}, Code: {data.get("code")}')
if data.get('code') == 0:
    seasons = data.get('data', {}).get('seasons', [])
    print(f'赛季数: {len(seasons)}')
    print(f'赛季: {[s.get("season") for s in seasons]}')

# 3. 轮次列表
print('\n【3. 轮次列表】')
r = requests.get('http://localhost:8000/api/league/BUNDESLIGA2/2026/rounds', timeout=5)
data = r.json()
print(f'状态: {r.status_code}, Code: {data.get("code")}')
if data.get('code') == 0:
    rounds = data.get('data', {}).get('rounds', [])
    print(f'轮次数: {len(rounds)}')
    if rounds:
        print(f'前3轮: {[r.get("round_name") for r in rounds[:3]]}')

# 4. 赛程
print('\n【4. 赛程】')
r = requests.get('http://localhost:8000/api/league/BUNDESLIGA2/2026/schedule?limit=3', timeout=5)
data = r.json()
print(f'状态: {r.status_code}, Code: {data.get("code")}')
if data.get('code') == 0:
    matches = data.get('data', {}).get('matches', [])
    print(f'比赛数: {len(matches)}')
    if matches:
        m = matches[0]
        print(f'样本: {m.get("match_date")} {m.get("home_team")} vs {m.get("away_team")}')

# 5. 积分榜
print('\n【5. 积分榜】')
r = requests.get('http://localhost:8000/api/league/BUNDESLIGA2/2026/standings?round_num=1', timeout=5)
data = r.json()
print(f'状态: {r.status_code}, Code: {data.get("code")}')
if data.get('code') == 0:
    standings = data.get('data', {}).get('standings', [])
    print(f'队伍数: {len(standings)}')
    if standings:
        print(f'前3名: {[s.get("team_name") for s in standings[:3]]}')

# 6. Elo排行
print('\n【6. Elo排行】')
r = requests.get('http://localhost:8000/api/league/BUNDESLIGA2/elo/ranking?season=2026&limit=5', timeout=5)
data = r.json()
print(f'状态: {r.status_code}, Code: {data.get("code")}')
if data.get('code') == 0:
    rankings = data.get('data', {}).get('rankings', [])
    print(f'队伍数: {len(rankings)}')
    for t in rankings[:3]:
        print(f'  {t.get("team_name")}: {t.get("elo_rating")}')

print('\n' + '=' * 60)
