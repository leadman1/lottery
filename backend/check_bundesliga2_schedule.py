# -*- coding: utf-8 -*-
"""
检查BUNDESLIGA2赛程数据
"""
import requests
import sys

sys.stdout.reconfigure(encoding='utf-8')

print('检查BUNDESLIGA2赛程:')
print('=' * 60)

# 测试不同赛季
for season in ['2026', '2025', '2021']:
    print(f'\n【{season}赛季】')
    r = requests.get(f'http://localhost:8000/api/league/BUNDESLIGA2/{season}/schedule?limit=5', timeout=5)
    data = r.json()
    if data.get('code') == 0:
        matches = data.get('data', {}).get('matches', [])
        print(f'  比赛数: {len(matches)}')
        if matches:
            for m in matches[:2]:
                print(f'  - {m.get("match_date")} {m.get("home_team")} vs {m.get("away_team")}')
    else:
        print(f'  错误: {data}')

# 测试G2对比
print('\n【对比G2 2026赛季】')
r = requests.get('http://localhost:8000/api/league/G2/2026/schedule?limit=5', timeout=5)
data = r.json()
if data.get('code') == 0:
    matches = data.get('data', {}).get('matches', [])
    print(f'  比赛数: {len(matches)}')
    if matches:
        for m in matches[:2]:
            print(f'  - {m.get("match_date")} {m.get("home_team")} vs {m.get("away_team")}')
