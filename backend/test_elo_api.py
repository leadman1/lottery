# -*- coding: utf-8 -*-
import requests

# 测试带season参数
for league in ['EPL', 'BUNDESLIGA', 'SERIEA', 'LALIGA', 'K1', 'EREDIVISIE']:
    try:
        # 不带season参数
        r1 = requests.get('http://localhost:8000/api/league/{}/elo/ranking?limit=3'.format(league), timeout=5)
        data1 = r1.json()
        
        # 带season参数
        r2 = requests.get('http://localhost:8000/api/league/{}/elo/ranking?limit=3&season=2025'.format(league), timeout=5)
        data2 = r2.json()
        
        if data2.get('code') == 0:
            rankings = data2.get('data', {}).get('rankings', [])
            if rankings:
                print('{} [2025]: 第1名={} Elo={}'.format(league, rankings[0].get('team_name'), rankings[0].get('elo_rating')))
            else:
                print('{} [2025]: 无数据'.format(league))
        else:
            print('{}: API错误 {}'.format(league, data2))
    except Exception as e:
        print('{}: 错误 {}'.format(league, e))
