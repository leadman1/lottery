# -*- coding: utf-8 -*-
import requests
import sys
sys.stdout.reconfigure(encoding='utf-8')

r = requests.get('http://localhost:8000/api/league/K1/elo/ranking?limit=20&season=2020')
print(f'Status: {r.status_code}')
data = r.json()
if data.get('code') == 0:
    print(f"返回 {len(data['data']['rankings'])} 支球队:")
    for item in data['data']['rankings']:
        print(f"  {item['rank']}. {item['team_name']}: {item['elo_rating']}")
else:
    print(f"Error: {data}")
