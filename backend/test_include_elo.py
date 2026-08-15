# -*- coding: utf-8 -*-
"""
测试include_elo参数
"""
import requests
import sys

sys.stdout.reconfigure(encoding='utf-8')

print('测试include_elo参数:')
print('=' * 60)

code = 'BUNDESLIGA2'
season = '2026'

# 不带include_elo
r = requests.get(f'http://localhost:8000/api/league/{code}/{season}/schedule?limit=5', timeout=5)
data = r.json()
print(f'不带include_elo: {len(data.get("data", {}).get("matches", []))}场')

# 带include_elo=false
r = requests.get(f'http://localhost:8000/api/league/{code}/{season}/schedule?limit=5&include_elo=false', timeout=5)
data = r.json()
print(f'include_elo=false: {len(data.get("data", {}).get("matches", []))}场')

# 带include_elo=true
r = requests.get(f'http://localhost:8000/api/league/{code}/{season}/schedule?limit=5&include_elo=true', timeout=5)
data = r.json()
print(f'include_elo=true: {len(data.get("data", {}).get("matches", []))}场')

# 对比G2
print('\n对比G2:')
code = 'G2'
r = requests.get(f'http://localhost:8000/api/league/{code}/{season}/schedule?limit=5', timeout=5)
data = r.json()
print(f'G2不带include_elo: {len(data.get("data", {}).get("matches", []))}场')

r = requests.get(f'http://localhost:8000/api/league/{code}/{season}/schedule?limit=5&include_elo=true', timeout=5)
data = r.json()
print(f'G2 include_elo=true: {len(data.get("data", {}).get("matches", []))}场')
