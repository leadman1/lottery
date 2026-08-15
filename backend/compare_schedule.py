# -*- coding: utf-8 -*-
"""
对比测试各联赛赛程
"""
import requests
import sys

sys.stdout.reconfigure(encoding='utf-8')

print('对比测试各联赛赛程:')
print('=' * 60)

leagues = ['BUNDESLIGA2', 'G2', 'K1', 'J1']
for code in leagues:
    r = requests.get(f'http://localhost:8000/api/league/{code}/2026/schedule?limit=5', timeout=5)
    data = r.json()
    matches = data.get('data', {}).get('matches', [])
    print(f'{code}: {len(matches)}场')
    if matches:
        m = matches[0]
        print(f'  样本: {m.get("match_date")} {m.get("home_team")} vs {m.get("away_team")}')
