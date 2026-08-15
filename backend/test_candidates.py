# -*- coding: utf-8 -*-
"""测试每日2串1候选API"""
import requests
import json
import sys
sys.stdout.reconfigure(encoding='utf-8')

# 测试candidates API
print('测试 /api/daily-parlay/candidates')
try:
    r = requests.get('http://localhost:8000/api/daily-parlay/candidates', timeout=30)
    print(f'状态: {r.status_code}')
    data = r.json()
    
    print(f'\n返回数据:')
    print(f'  period: {data.get("period")}')
    print(f'  count: {data.get("count")}')
    print(f'  message: {data.get("message")}')
    
    candidates = data.get('candidates', [])
    print(f'  candidates数量: {len(candidates)}')
    
    if candidates:
        print('\n前5条候选:')
        for i, c in enumerate(candidates[:5]):
            print(f'  {i+1}. {c.get("home_team")} vs {c.get("away_team")}')
            print(f'     置信度: {c.get("confidence", 0)*100:.1f}%')
            print(f'     档位: {c.get("tiers_passed")}')
            print(f'     状态: {c.get("status")}')
            print(f'     原因: {c.get("reason")}')
    else:
        print(f'\n无候选数据，message: {data.get("message")}')
        
except Exception as e:
    print(f'异常: {e}')
    import traceback
    traceback.print_exc()
