# -*- coding: utf-8 -*-
import requests
import sys
sys.stdout.reconfigure(encoding='utf-8')

# 测试导入API
r = requests.get('http://localhost:8000/api/import/preview/K1')
print(f'Status: {r.status_code}')
data = r.json()
if data.get('code') == 0:
    print('API正常!')
    print(f'标准字段数量: {len(data["data"]["default_mappings"])}')
    print('字段列表:', list(data['data']['default_mappings'].keys())[:5], '...')
else:
    print('Error:', data)
