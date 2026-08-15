# -*- coding: utf-8 -*-
"""
检查BUNDESLIGA2历史表数据
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('检查BUNDESLIGA2历史表:')
print('=' * 60)

# 检查history_g2表
print('\n【history_g2表】')
c.execute('SELECT COUNT(*) FROM history_g2')
print(f'  总记录: {c.fetchone()[0]}')

c.execute('SELECT season, COUNT(*) FROM history_g2 GROUP BY season ORDER BY season')
for r in c.fetchall():
    print(f'  {r[0]}赛季: {r[1]}场')

# 检查BUNDESLIGA2赛季
print('\n【history_g2 2026赛季样本】')
c.execute('SELECT match_date, home_team, away_team, home_score, away_score FROM history_g2 WHERE season="2026" LIMIT 3')
for r in c.fetchall():
    print(f'  {r[0]} {r[1]} vs {r[2]} ({r[3]}-{r[4]})')

# 检查前端请求的参数
print('\n【前端请求测试】')
r = requests.get('http://localhost:8000/api/league/BUNDESLIGA2/2026/schedule?limit=3', timeout=5)
data = r.json()
print(f'  URL: /api/league/BUNDESLIGA2/2026/schedule?limit=3')
print(f'  Code: {data.get("code")}')
print(f'  比赛数: {len(data.get("data", {}).get("matches", []))}')

conn.close()
