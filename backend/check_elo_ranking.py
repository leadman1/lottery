# -*- coding: utf-8 -*-
import requests
import json

r = requests.get('http://localhost:8000/api/league/K1/elo/ranking?limit=5&season=2026')
data = r.json()
if data.get('code') == 0:
    rankings = data.get('data', {}).get('rankings', [])
    print(f'Elo排行: {len(rankings)}支球队')
    for t in rankings[:3]:
        print(f'  {t.get("rank")}. {t.get("team_name")} - Elo:{t.get("elo_rating")} 胜率:{t.get("win_rate")}% 场次:{t.get("match_count")}')
else:
    print(f'API错误: {data}')
