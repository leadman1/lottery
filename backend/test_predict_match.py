# -*- coding: utf-8 -*-
"""测试预测接口"""
import requests
import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

# 测试预测ID=219的比赛
match_id = 219
print(f'测试预测比赛 ID={match_id}')

try:
    r = requests.post(f'http://localhost:8000/api/predictions/predict/{match_id}', timeout=120)
    print(f'状态: {r.status_code}')
    
    if r.status_code == 200:
        data = r.json()
        print(f'code: {data.get("code")}')
        print(f'message: {data.get("message")}')
        
        if data.get('code') == 0:
            pred = data.get('data', {})
            print(f'\n预测结果:')
            print(f'  推荐: {pred.get("recommendation")}')
            print(f'  置信度: {pred.get("confidence")}')
            print(f'  期望值: {pred.get("expected_value")}')
        else:
            print(f'错误: {data.get("message")}')
    else:
        print(f'错误: {r.text[:500]}')
except Exception as e:
    print(f'异常: {e}')
    import traceback
    traceback.print_exc()
