# -*- coding: utf-8 -*-
import requests
import sys
import sqlite3
sys.stdout.reconfigure(encoding='utf-8')

BASE = 'http://localhost:8000'

print('=== 检查前端API数据 ===\n')

# 1. 获取赛季列表
print('1. 获取赛季列表:')
r = requests.get(f'{BASE}/api/league/K1/seasons')
print(f'   Status: {r.status_code}')
data = r.json()
print(f'   Response: {data}')

# 2. 获取赛程
print('\n2. 获取2026赛季赛程:')
r = requests.get(f'{BASE}/api/league/K1/2026/schedule?limit=5')
print(f'   Status: {r.status_code}')
data = r.json()
print(f'   Response: {str(data)[:500]}')

# 3. 检查数据库数据
print('\n3. 数据库 league_match 表:')
conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

c.execute('SELECT COUNT(*) FROM league_match WHERE league_code=?', ('K1',))
print(f'   总记录: {c.fetchone()[0]}')

c.execute('SELECT season, COUNT(*) FROM league_match WHERE league_code=? GROUP BY season', ('K1',))
print('   各赛季:')
for row in c.fetchall():
    print(f'   - {row[0]}: {row[1]}场')

conn.close()
