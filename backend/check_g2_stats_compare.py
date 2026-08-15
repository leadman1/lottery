# -*- coding: utf-8 -*-
"""
检查G2 team_season_stats数据
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('检查G2 team_season_stats数据:')
print('=' * 60)

# 检查每赛季的轮次分布
c.execute('SELECT season, MIN(round_number), MAX(round_number), COUNT(DISTINCT round_number) FROM team_season_stats WHERE league_code="G2" GROUP BY season ORDER BY season')
for r in c.fetchall():
    print(f'  {r[0]}: 最小={r[1]}, 最大={r[2]}, 不同轮次={r[3]}')

# 对比其他联赛（如K1）
print('\n对比K1:')
c.execute('SELECT season, MIN(round_number), MAX(round_number), COUNT(DISTINCT round_number) FROM team_season_stats WHERE league_code="K1" GROUP BY season ORDER BY season')
for r in c.fetchall():
    print(f'  {r[0]}: 最小={r[1]}, 最大={r[2]}, 不同轮次={r[3]}')

conn.close()
