# -*- coding: utf-8 -*-
import requests
import sys
sys.stdout.reconfigure(encoding='utf-8')

# 测试第1轮
r = requests.get('http://localhost:8000/api/league/BUNDESLIGA2/2026/standings?round_num=1', timeout=5)
data = r.json()
standings = data.get('data', {}).get('standings', [])
print(f'第1轮积分榜: {len(standings)}队')
if standings:
    s = standings[0]
    print(f'  第一名: {s.get("team_name")}, 积分:{s.get("points")}, Elo:{s.get("elo_rating")}')

# 测试第34轮
r = requests.get('http://localhost:8000/api/league/BUNDESLIGA2/2026/standings?round_num=34', timeout=5)
data = r.json()
standings = data.get('data', {}).get('standings', [])
print(f'第34轮积分榜: {len(standings)}队')
if standings:
    s = standings[0]
    print(f'  第一名: {s.get("team_name")}, 积分:{s.get("points")}, Elo:{s.get("elo_rating")}')
