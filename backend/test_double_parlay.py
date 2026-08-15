# -*- coding: utf-8 -*-
"""测试双选2串1API"""
import requests
import json
import sys
sys.stdout.reconfigure(encoding='utf-8')

# 测试 /api/double-parlay/matches
print('测试 /api/double-parlay/matches')
try:
    r = requests.get('http://localhost:8000/api/double-parlay/matches', timeout=30)
    print(f'状态: {r.status_code}')
    data = r.json()
    print(f'期次: {data.get("period")}')
    print(f'总比赛数: {data.get("total_matches")}')
    print(f'推荐数: {data.get("recommended_count")}')
    
    matches = data.get('matches', [])
    print(f'\n比赛列表前5条:')
    for i, m in enumerate(matches[:5]):
        print(f'  {i+1}. {m.get("home_team")} vs {m.get("away_team")}')
        print(f'     推荐: {m.get("recommended")}, 原因: {m.get("recommend_reason")}')
        bd = m.get('best_double')
        if bd:
            print(f'     双选: {bd.get("direction1")}+{bd.get("direction2")} @ {bd.get("double_odds")}')
        print(f'     置信度: {m.get("confidence", 0)*100:.1f}%')
except Exception as e:
    print(f'异常: {e}')
    import traceback
    traceback.print_exc()

# 测试配置
print('\n\n测试 /api/double-parlay/config')
try:
    r = requests.get('http://localhost:8000/api/double-parlay/config', timeout=30)
    print(f'配置: {json.dumps(r.json(), indent=2, ensure_ascii=False)}')
except Exception as e:
    print(f'异常: {e}')
