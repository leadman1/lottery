# -*- coding: utf-8 -*-
"""
测试BUNDESLIGA2赛季列表和赛程
"""
import requests
import sys

sys.stdout.reconfigure(encoding='utf-8')

print('测试BUNDESLIGA2前端请求:')
print('=' * 60)

# 1. 获取赛季列表
print('\n【1. 赛季列表】')
r = requests.get('http://localhost:8000/api/league/BUNDESLIGA2/seasons', timeout=5)
data = r.json()
print(f'  URL: /api/league/BUNDESLIGA2/seasons')
print(f'  Code: {data.get("code")}')
if data.get('code') == 0:
    seasons = data.get('data', {}).get('seasons', [])
    print(f'  赛季数: {len(seasons)}')
    if seasons:
        print(f'  赛季: {[s.get("season") for s in seasons]}')

# 2. 获取2026赛季赛程（带轮次筛选）
print('\n【2. 2026赛季赛程（不筛选轮次）】')
r = requests.get('http://localhost:8000/api/league/BUNDESLIGA2/2026/schedule?limit=10', timeout=5)
data = r.json()
print(f'  URL: /api/league/BUNDESLIGA2/2026/schedule?limit=10')
print(f'  Code: {data.get("code")}')
matches = data.get('data', {}).get('matches', [])
print(f'  比赛数: {len(matches)}')

# 3. 获取轮次列表
print('\n【3. 2026赛季轮次列表】')
r = requests.get('http://localhost:8000/api/league/BUNDESLIGA2/2026/rounds', timeout=5)
data = r.json()
print(f'  URL: /api/league/BUNDESLIGA2/2026/rounds')
print(f'  Code: {data.get("code")}')
rounds = data.get('data', {}).get('rounds', [])
print(f'  轮次数: {len(rounds)}')
if rounds:
    print(f'  前5轮: {[r.get("round_name") for r in rounds[:5]]}')

# 4. 获取第1轮赛程
print('\n【4. 2026赛季第1轮赛程】')
r = requests.get('http://localhost:8000/api/league/BUNDESLIGA2/2026/schedule?round_num=1&limit=10', timeout=5)
data = r.json()
print(f'  URL: /api/league/BUNDESLIGA2/2026/schedule?round_num=1&limit=10')
print(f'  Code: {data.get("code")}')
matches = data.get('data', {}).get('matches', [])
print(f'  比赛数: {len(matches)}')
if matches:
    for m in matches[:3]:
        print(f'    {m.get("match_date")} {m.get("home_team")} vs {m.get("away_team")}')

# 5. 检查数据库中2026赛季第1轮数据
print('\n【5. 数据库中2026赛季第1轮数据】')
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()
c.execute('SELECT match_date, home_team, away_team FROM history_g2 WHERE season="2026" AND round_number=1 LIMIT 3')
for r in c.fetchall():
    print(f'    {r[0]} {r[1]} vs {r[2]}')
conn.close()
