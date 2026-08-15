# -*- coding: utf-8 -*-
"""
历史规律API测试
"""
import requests
import sys

sys.stdout.reconfigure(encoding='utf-8')

print('测试历史规律API:')
print('=' * 60)

# 测试K联赛历史规律统计
print('\n【1. K联赛历史规律统计】')
r = requests.get('http://localhost:8000/api/history/stats?league=K1', timeout=5)
data = r.json()
print(f'  URL: /api/history/stats?league=K1')
print(f'  Code: {data.get("code")}')
if data.get('code') == 0:
    stats = data.get('data', {})
    print(f'  总场次: {stats.get("total_matches")}')
    print(f'  主队胜率: {stats.get("home_win_rate")}%')
    print(f'  平局率: {stats.get("draw_rate")}%')
    print(f'  客队胜率: {stats.get("away_win_rate")}%')

# 测试K联赛筛选条件
print('\n【2. K联赛筛选条件】')
r = requests.get('http://localhost:8000/api/history/filters?league=K1', timeout=5)
data = r.json()
print(f'  URL: /api/history/filters?league=K1')
print(f'  Code: {data.get("code")}')
if data.get('code') == 0:
    filters = data.get('data', {})
    print(f'  赛季: {filters.get("seasons", [])[:5]}...')
    print(f'  球队数: {len(filters.get("teams", []))}')

# 测试K联赛历史比赛列表
print('\n【3. K联赛历史比赛列表】')
r = requests.get('http://localhost:8000/api/history/matches?league=K1&page=1&page_size=5', timeout=5)
data = r.json()
print(f'  URL: /api/history/matches?league=K1&page=1&page_size=5')
print(f'  Code: {data.get("code")}')
if data.get('code') == 0:
    result = data.get('data', {})
    matches = result.get('matches', [])
    print(f'  总数: {result.get("total")}')
    print(f'  本页: {len(matches)}')
    for m in matches[:3]:
        print(f'    {m.get("match_date")} {m.get("home_team")} vs {m.get("away_team")} ({m.get("home_score")}-{m.get("away_score")})')

# 测试德乙历史规律统计
print('\n【4. 德乙历史规律统计】')
r = requests.get('http://localhost:8000/api/history/stats?league=BUNDESLIGA2', timeout=5)
data = r.json()
print(f'  URL: /api/history/stats?league=BUNDESLIGA2')
print(f'  Code: {data.get("code")}')
if data.get('code') == 0:
    stats = data.get('data', {})
    print(f'  总场次: {stats.get("total_matches")}')
    print(f'  主队胜率: {stats.get("home_win_rate")}%')
