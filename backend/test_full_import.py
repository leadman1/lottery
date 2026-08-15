# -*- coding: utf-8 -*-
"""
测试完整导入流程
"""
import requests
import sys
import os
sys.stdout.reconfigure(encoding='utf-8')

BASE_URL = 'http://localhost:8000'

# 1. 测试preview API
print('【1. 测试预览API】')
r = requests.get(f'{BASE_URL}/api/import/preview/K1')
print(f'  Status: {r.status_code}')
data = r.json()
if data.get('code') == 0:
    print(f'  成功！字段数: {len(data["data"]["default_mappings"])}')

# 2. 测试上传Excel
print('\n【2. 测试上传Excel】')
EXCEL_PATH = r'c:\Users\Administrator\WorkBuddy\20260524112247\韩K联_数据总表_2020-2026.xlsx'
if os.path.exists(EXCEL_PATH):
    files = {'file': open(EXCEL_PATH, 'rb')}
    r = requests.post(f'{BASE_URL}/api/import/parse', files=files)
    print(f'  Status: {r.status_code}')
    data = r.json()
    if data.get('code') == 0:
        print(f'  成功！总行数: {data["data"]["total_rows"]}')
        print(f'  检测到的映射: {list(data["data"]["detected_mappings"].keys())[:5]}...')
    files['file'].close()
else:
    print(f'  文件不存在: {EXCEL_PATH}')

# 3. 测试联赛状态
print('\n【3. 测试联赛状态】')
r = requests.get(f'{BASE_URL}/api/import/status/K1')
print(f'  Status: {r.status_code}')
data = r.json()
if data.get('code') == 0:
    print(f'  比赛数: {data["data"]["match_count"]}')

print('\n所有测试完成!')
