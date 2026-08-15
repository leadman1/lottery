# -*- coding: utf-8 -*-
import requests
import sys
sys.stdout.reconfigure(encoding='utf-8')

print('测试K联赛积分榜API')
print('=' * 60)

# 测试积分榜API
r = requests.get('http://localhost:8000/api/league/K1/2026/standings?round_num=25', timeout=5)
data = r.json()
print(f'状态码: {r.status_code}')
print(f'响应: {data}')
