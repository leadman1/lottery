# -*- coding: utf-8 -*-
"""
检查日职J1页面API
"""
import requests
import json

print('=' * 60)
print('日职J1页面 API检查')
print('=' * 60)

# 1. 检查联赛列表
print('\n【1. 联赛列表】')
r = requests.get('http://localhost:8000/api/league/leagues', timeout=5)
data = r.json()
if data.get('code') == 0:
    leagues = data['data']['leagues']
    j1 = [l for l in leagues if l['league_code'] == 'J1']
    print(f'   J1联赛: {j1}')

# 2. 检查赛季列表
print('\n【2. 赛季列表】')
r = requests.get('http://localhost:8000/api/league/J1/seasons', timeout=5)
data = r.json()
if data.get('code') == 0:
    seasons = data['data']['seasons']
    print(f'   赛季数: {len(seasons)}')
    print(f'   赛季: {[s["season"] for s in seasons]}')

# 3. 检查轮次
print('\n【3. 轮次数据】')
r = requests.get('http://localhost:8000/api/league/J1/2020/rounds', timeout=5)
data = r.json()
if data.get('code') == 0:
    rounds = data['data']['rounds']
    print(f'   轮次数: {len(rounds)}')
    print(f'   前3轮: {[r["round_number"] for r in rounds[:3]]}')

# 4. 检查赛程
print('\n【4. 赛程数据】')
r = requests.get('http://localhost:8000/api/league/J1/2020/schedule?limit=3', timeout=5)
data = r.json()
if data.get('code') == 0:
    matches = data['data']['matches']
    print(f'   比赛数: {len(matches)}')
    if matches:
        print(f'   第1场: {matches[0].get("home_team")} vs {matches[0].get("away_team")}')

# 5. 检查积分榜
print('\n【5. 积分榜数据】')
r = requests.get('http://localhost:8000/api/league/J1/2020/standings?round_num=1', timeout=5)
data = r.json()
if data.get('code') == 0:
    standings = data['data']['standings']
    print(f'   积分榜队伍数: {len(standings)}')
    if standings:
        print(f'   第1名: {standings[0].get("team_name")} {standings[0].get("points")}分')

# 6. 检查Elo关联
print('\n【6. 积分榜+Elo关联】')
r = requests.get('http://localhost:8000/api/league/J1/2020/standings?round_num=1', timeout=5)
data = r.json()
if data.get('code') == 0:
    standings = data['data']['standings']
    elo_count = sum(1 for s in standings if s.get('elo_rating'))
    print(f'   有Elo的队伍: {elo_count}/{len(standings)}')
    if standings:
        s = standings[0]
        print(f'   样本: {s.get("team_name")} Elo={s.get("elo_rating")}')

# 7. 检查Elo排行
print('\n【7. Elo排行】')
r = requests.get('http://localhost:8000/api/league/J1/elo/ranking?limit=5', timeout=5)
data = r.json()
if data.get('code') == 0:
    rankings = data['data']['rankings']
    print(f'   Elo排行队伍数: {len(rankings)}')
    for t in rankings[:3]:
        print(f'   {t.get("team_name")}: {t.get("elo_rating")}')

print('\n' + '=' * 60)
