# -*- coding: utf-8 -*-
import requests
import json

r = requests.get('http://localhost:8000/api/league/K1/2026/standings?round_num=1')
data = r.json()
if data.get('code') == 0:
    standings = data.get('data', {}).get('standings', [])
    print(f'2026赛季第1轮积分榜: {len(standings)}支球队')
    for s in standings[:5]:
        print(f'  {s.get("position")}. {s.get("team_name")} - {s.get("points")}分 (胜{s.get("wins")}平{s.get("draws")}负{s.get("losses")})')
else:
    print(f'API错误: {data}')
