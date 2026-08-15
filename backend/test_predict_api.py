# -*- coding: utf-8 -*-
"""测试预测分析接口"""
import requests
import json

# 测试预测分析接口
try:
    # 获取今天的比赛
    r = requests.get('http://localhost:8000/api/jc/today', timeout=10)
    data = r.json()
    if data.get('code') == 0:
        matches = data.get('data', {}).get('matches', [])
        print(f'今日比赛数: {len(matches)}')
        if matches:
            match_id = matches[0].get('id')
            print(f'测试比赛ID: {match_id}')
            
            # 测试预测分析
            r2 = requests.post(f'http://localhost:8000/api/predict/match/{match_id}', timeout=60)
            result = r2.json()
            print(f'预测结果: code={result.get("code")}')
            if result.get('code') != 0:
                print(f'错误信息: {result.get("message")}')
            else:
                print('预测成功!')
    else:
        print(f'获取比赛失败: {data}')
except Exception as e:
    print(f'错误: {e}')
    import traceback
    traceback.print_exc()
