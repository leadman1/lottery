# -*- coding: utf-8 -*-
"""
模拟前端请求测试
"""
import requests
import sys

sys.stdout.reconfigure(encoding='utf-8')

print('模拟前端请求测试:')
print('=' * 60)

# 模拟前端请求
code = 'BUNDESLIGA2'
season = '2026'

# 轮次列表
print(f'\n【1. 获取{code} {season}赛季轮次】')
r = requests.get(f'http://localhost:8000/api/league/{code}/{season}/rounds', timeout=5)
data = r.json()
rounds = data.get('data', {}).get('rounds', [])
print(f'  轮次数: {len(rounds)}')
if rounds:
    print(f'  前3轮: {[r.get("round_name") for r in rounds[:3]]}')

# 赛程
print(f'\n【2. 获取{code} {season}赛季赛程】')
r = requests.get(f'http://localhost:8000/api/league/{code}/{season}/schedule?limit=200&include_elo=false', timeout=5)
data = r.json()
matches = data.get('data', {}).get('matches', [])
print(f'  比赛数: {len(matches)}')
if matches:
    print(f'  样本1: {matches[0].get("match_date")} {matches[0].get("home_team")} vs {matches[0].get("away_team")}')
    print(f'  样本2: {matches[1].get("match_date")} {matches[1].get("home_team")} vs {matches[1].get("away_team")}')

# 积分榜
print(f'\n【3. 获取{code} {season}赛季积分榜】')
r = requests.get(f'http://localhost:8000/api/league/{code}/{season}/standings', timeout=5)
data = r.json()
standings = data.get('data', {}).get('standings', [])
print(f'  队伍数: {len(standings)}')
if standings:
    print(f'  前3名: {[s.get("team_name") for s in standings[:3]]}')

# Elo排行
print(f'\n【4. 获取{code} {season}赛季Elo排行】')
r = requests.get(f'http://localhost:8000/api/league/{code}/elo/ranking?season={season}&limit=5', timeout=5)
data = r.json()
rankings = data.get('data', {}).get('rankings', [])
print(f'  队伍数: {len(rankings)}')
if rankings:
    for t in rankings[:3]:
        print(f'  {t.get("team_name")}: {t.get("elo_rating")}')
