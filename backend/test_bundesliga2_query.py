# -*- coding: utf-8 -*-
"""
测试BUNDESLIGA2数据库查询
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('测试BUNDESLIGA2数据库查询:')
print('=' * 60)

# 1. 查询2026赛季积分榜
print('\n【1. 查询2026赛季积分榜】')
c.execute('''
    SELECT team_name, played, points 
    FROM team_season_stats 
    WHERE league_code="BUNDESLIGA2" AND season="2026" AND round_number=(
        SELECT MAX(round_number) FROM team_season_stats WHERE league_code="BUNDESLIGA2" AND season="2026"
    )
    ORDER BY points DESC
    LIMIT 5
''')
print('结果:')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]}场 {r[2]}分')

# 2. 查询Elo排行
print('\n【2. 查询2026赛季Elo排行】')
c.execute('''
    SELECT team_name, elo
    FROM team_elo_round
    WHERE league_code="BUNDESLIGA2" AND season="2026" AND round_number=(
        SELECT MAX(round_number) FROM team_elo_round WHERE league_code="BUNDESLIGA2" AND season="2026"
    )
    ORDER BY elo DESC
    LIMIT 5
''')
print('结果:')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]}')

# 3. 查询最大轮次
print('\n【3. 查询最大轮次】')
c.execute('SELECT MAX(round_number) FROM team_season_stats WHERE league_code="BUNDESLIGA2" AND season="2026"')
max_round = c.fetchone()[0]
print(f'team_season_stats最大轮次: {max_round}')

c.execute('SELECT MAX(round_number) FROM team_elo_round WHERE league_code="BUNDESLIGA2" AND season="2026"')
max_round_elo = c.fetchone()[0]
print(f'team_elo_round最大轮次: {max_round_elo}')

conn.close()
