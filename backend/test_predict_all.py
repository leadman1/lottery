# -*- coding: utf-8 -*-
"""测试预测接口"""
import requests
import json
import sys
sys.stdout.reconfigure(encoding='utf-8')

# 测试predict-all接口
print('测试 predict-all 接口...')
try:
    r = requests.post('http://localhost:8000/api/predictions/predict-all', timeout=300)
    print(f'状态: {r.status_code}')
    
    # 保存完整响应
    with open('predict_all_result.json', 'w', encoding='utf-8') as f:
        json.dump(r.json(), f, indent=2, ensure_ascii=False)
    print('结果已保存到 predict_all_result.json')
    
    data = r.json()
    print('\n响应内容:')
    print(json.dumps(data, indent=2, ensure_ascii=False)[:2000])

except Exception as e:
    print(f'异常: {e}')
    import traceback
    traceback.print_exc()
