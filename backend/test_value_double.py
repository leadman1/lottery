# -*- coding: utf-8 -*-
"""测试高赔双选API"""
import requests
import json
import sys
sys.stdout.reconfigure(encoding='utf-8')

# 测试今日高赔双选
print('测试 /api/value-doubles/today')
try:
    r = requests.get('http://localhost:8000/api/value-doubles/today', timeout=30)
    print(f'状态: {r.status_code}')
    data = r.json()
    
    print(f'\n返回数据:')
    print(json.dumps(data, indent=2, ensure_ascii=False)[:1500])
        
except Exception as e:
    print(f'异常: {e}')
    import traceback
    traceback.print_exc()
