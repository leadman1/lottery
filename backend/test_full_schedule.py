# -*- coding: utf-8 -*-
"""
测试BUNDESLIGA2完整赛程
"""
import requests
import sys

sys.stdout.reconfigure(encoding='utf-8')

r = requests.get('http://localhost:8000/api/league/BUNDESLIGA2/2026/schedule?limit=200', timeout=5)
data = r.json()
print(f'code: {data.get("code")}')
matches = data.get('data', {}).get('matches', [])
print(f'matches: {len(matches)}')
if matches:
    print('样本:')
    for m in matches[:3]:
        print(f'  {m.get("match_date")} {m.get("home_team")} vs {m.get("away_team")}')
