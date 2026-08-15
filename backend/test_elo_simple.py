# -*- coding: utf-8 -*-
import requests
import time

time.sleep(2)

# 测试各联赛API
for league in ['K1', 'EPL', 'BUNDESLIGA', 'SERIEA', 'LALIGA']:
    try:
        # 带season参数
        r = requests.get('http://localhost:8000/api/league/{}/elo/ranking?limit=3&season=2025'.format(league), timeout=30)
        data = r.json()
        if data.get('code') == 0:
            rankings = data.get('data', {}).get('rankings', [])
            if rankings:
                print('{}: 第1名={} Elo={}'.format(league, rankings[0].get('team_name'), rankings[0].get('elo_rating')))
            else:
                print('{}: 无数据'.format(league))
        else:
            print('{}: API错误'.format(league))
    except Exception as e:
        print('{}: 错误'.format(league))
