# -*- coding: utf-8 -*-
"""
测试BUNDESLIGA2积分榜和Elo数据
"""
import requests
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

print('测试BUNDESLIGA2积分榜和Elo:')
print('=' * 60)

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

code = 'BUNDESLIGA2'
season = '2026'

# 1. 测试第1轮积分榜
print('\n【1. 第1轮积分榜】')
r = requests.get(f'http://localhost:8000/api/league/{code}/{season}/standings?round_num=1', timeout=5)
data = r.json()
standings = data.get('data', {}).get('standings', [])
print(f'  队伍数: {len(standings)}')
if standings:
    s = standings[0]
    print(f'  样本: {s.get("team_name")} - 积分:{s.get("points")} - Elo:{s.get("elo_rating")}')
    print(f'  字段: {list(s.keys())}')

# 2. 测试最后一轮积分榜
print('\n【2. 最后一轮积分榜】')
c.execute('SELECT MAX(round_number) FROM team_season_stats WHERE league_code="G2" AND season="2026" AND round_number < 1000')
max_round = c.fetchone()[0]
print(f'  最大正常轮次: {max_round}')

r = requests.get(f'http://localhost:8000/api/league/{code}/{season}/standings?round_num={max_round}', timeout=5)
data = r.json()
standings = data.get('data', {}).get('standings', [])
print(f'  队伍数: {len(standings)}')
if standings:
    for s in standings[:5]:
        print(f'  {s.get("team_name")}: {s.get("points")}分, Elo:{s.get("elo_rating")}')

# 3. 测试Elo数据
print('\n【3. Elo数据】')
r = requests.get(f'http://localhost:8000/api/league/{code}/elo/ranking?season={season}&limit=20', timeout=5)
data = r.json()
rankings = data.get('data', {}).get('rankings', [])
print(f'  队伍数: {len(rankings)}')
for t in rankings[:5]:
    print(f'  {t.get("team_name")}: {t.get("elo_rating")}')

# 4. 检查team_elo_round中的Elo数据
print('\n【4. team_elo_round中的Elo数据】')
c.execute('SELECT COUNT(*) FROM team_elo_round WHERE league_code="G2" AND season="2026" AND round_number=?', (max_round,))
print(f'  第{max_round}轮Elo记录数: {c.fetchone()[0]}')

# 5. 检查team_season_stats中是否有elo_rating字段
print('\n【5. team_season_stats数据】')
c.execute('SELECT team_name, elo_rating FROM team_season_stats WHERE league_code="G2" AND season="2026" AND round_number=? LIMIT 3', (max_round,))
for r in c.fetchall():
    print(f'  {r[0]}: elo_rating={r[1]}')

conn.close()
