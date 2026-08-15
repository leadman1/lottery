# -*- coding: utf-8 -*-
import requests
import json

# 获取2026赛季的比赛详情
r = requests.get('http://localhost:8000/api/fetch/league-match/K1_31143')
data = r.json()

match = data.get('match', {})
print('比赛: {} vs {} ({}赛季)'.format(match.get('home_team'), match.get('away_team'), match.get('season')))

h2h = data.get('head_to_head', [])
print('历史交锋: {}场'.format(len(h2h)))
for h in h2h[:5]:
    print('  {} {} {} {} [{}]'.format(h.get('match_date')[:10], h.get('home_team'), h.get('full_score'), h.get('away_team'), h.get('result')))
