# -*- coding: utf-8 -*-
"""测试预测ID=220的比赛"""
import requests
import sys
sys.stdout.reconfigure(encoding='utf-8')

# 测试预测ID=220的比赛
match_id = 220
print(f'测试预测比赛 ID={match_id}')

r = requests.post(f'http://localhost:8000/api/predictions/predict/{match_id}', timeout=120)
print(f'状态: {r.status_code}')

if r.status_code == 200:
    data = r.json()
    code = data.get('code')
    message = data.get('message')
    print(f'code: {code}')
    print(f'message: {message}')
    
    if code == 0:
        pred = data.get('data', {})
        print(f'预测结果:')
        print(f'  推荐: {pred.get("recommendation")}')
        print(f'  置信度: {pred.get("confidence")}')
        print(f'  期望值: {pred.get("expected_value")}')
    else:
        print(f'错误: {message}')
elif r.status_code == 400:
    print(f'错误: {r.json()}')
