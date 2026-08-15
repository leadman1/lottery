# -*- coding: utf-8 -*-
import requests
import json

r = requests.get('http://localhost:8000/api/fetch/league-match/K1_29823')
data = r.json()
print('赔率数据:')
for o in data.get('odds', []):
    bm = o.get('bookmaker', '')
    home = o.get('home_win')
    draw = o.get('draw')
    away = o.get('away_win')
    hc = o.get('handicap')
    hh = o.get('handicap_home')
    ha = o.get('handicap_away')
    if home is not None:
        print(f'  {bm}: 主胜={home}, 平局={draw}, 客胜={away}')
    elif hc is not None:
        print(f'  {bm}: 盘口={hc}, 上盘={hh}, 下盘={ha}')
