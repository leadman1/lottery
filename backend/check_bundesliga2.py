# -*- coding: utf-8 -*-
"""
检查BUNDESLIGA2联赛
"""
import requests
import sys

sys.stdout.reconfigure(encoding='utf-8')

# 检查BUNDESLIGA2联赛
r = requests.get('http://localhost:8000/api/league/leagues', timeout=5)
data = r.json()

if data.get('code') == 0:
    leagues = data['data']['leagues']
    print('所有联赛:')
    for l in leagues:
        print(f'  {l.get("league_code")}: {l.get("league_name")}')
    
    print()
    print('查找德乙相关联赛:')
    for l in leagues:
        code = str(l.get('league_code', '')).lower()
        name = str(l.get('league_name', ''))
        if '德' in name or 'bun' in code or 'g2' in code or '2' in code:
            print(f'  {l.get("league_code")}: {name}')
else:
    print(f'API错误: {data}')
