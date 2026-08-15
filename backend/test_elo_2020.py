# -*- coding: utf-8 -*-
import requests
import sys
sys.stdout.reconfigure(encoding='utf-8')

# 测试2020年ELO排名
r = requests.get('http://localhost:8000/api/league/K1/elo/ranking?limit=10&season=2020')
print(f'2020年ELO Status: {r.status_code}')
data = r.json()
if data.get('code') == 0:
    print('2020年 ELO Ranking Success!')
    for item in data['data']['rankings'][:10]:
        print(f"  {item['rank']}. {item['team_name']}: {item['elo_rating']}")
else:
    print(f"Error: {data}")

# 测试2026年
print()
r = requests.get('http://localhost:8000/api/league/K1/elo/ranking?limit=10&season=2026')
print(f'2026年ELO Status: {r.status_code}')
data = r.json()
if data.get('code') == 0:
    print('2026年 ELO Ranking Success!')
    for item in data['data']['rankings'][:10]:
        print(f"  {item['rank']}. {item['team_name']}: {item['elo_rating']}")
else:
    print(f"Error: {data}")
