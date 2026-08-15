# -*- coding: utf-8 -*-
import requests
import sys

sys.stdout.reconfigure(encoding='utf-8')

# 获取积分榜
r = requests.get('http://localhost:8000/api/league/BUNDESLIGA2/2026/standings?round_num=34', timeout=5)
data = r.json()
standings = data.get('data', {}).get('standings', [])

print(f'积分榜队伍数: {len(standings)}')
print('\n前5名详细数据:')
for s in standings[:5]:
    print(f'  {s.get("team_name")}:')
    print(f'    points: {s.get("points")}')
    print(f'    elo_rating: {s.get("elo_rating")}')
    print(f'    所有字段: {list(s.keys())}')
