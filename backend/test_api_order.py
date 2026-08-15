# -*- coding: utf-8 -*-
"""
测试API返回的赛程排序 - 详细版
"""
import requests
import sys
sys.stdout.reconfigure(encoding='utf-8')

print('API返回的2026赛季赛程:')
print('=' * 80)

r = requests.get('http://localhost:8000/api/league/J1/2026/schedule?limit=20')
data = r.json()

if data.get('code') == 0:
    matches = data['data']['matches']
    for i, m in enumerate(matches):
        score = f"{m.get('home_score')}-{m.get('away_score')}" if m.get('home_score') is not None else '待定'
        print(f"{i+1:2}. {m.get('match_date')} [{m.get('round_name')}] {m.get('home_team')} vs {m.get('away_team')} ({score})")
else:
    print(f"API错误: {data}")

print()
print('=' * 80)
print('后10场:')

r2 = requests.get('http://localhost:8000/api/league/J1/2026/schedule?limit=200')
data2 = r2.json()
if data2.get('code') == 0:
    matches = data2['data']['matches']
    for i, m in enumerate(matches[-10:], len(matches)-9):
        score = f"{m.get('home_score')}-{m.get('away_score')}" if m.get('home_score') is not None else '待定'
        print(f"{i:2}. {m.get('match_date')} [{m.get('round_name')}] {m.get('home_team')} vs {m.get('away_team')} ({score})")
