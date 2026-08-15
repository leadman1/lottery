# -*- coding: utf-8 -*-
"""
检查BUNDESLIGA2积分榜数据
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('检查BUNDESLIGA2积分榜数据:')
print('=' * 60)

# 检查team_season_stats
c.execute('SELECT COUNT(*) FROM team_season_stats WHERE league_code="BUNDESLIGA2"')
print(f'team_season_stats: {c.fetchone()[0]}条')

# 检查round_number分布
c.execute('SELECT season, MIN(round_number), MAX(round_number) FROM team_season_stats WHERE league_code="BUNDESLIGA2" GROUP BY season ORDER BY season')
print('\nround_number分布:')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]} - {r[2]}')

# 检查2026赛季数据
print('\n2026赛季BUNDESLIGA2积分榜:')
c.execute('SELECT COUNT(*) FROM team_season_stats WHERE league_code="BUNDESLIGA2" AND season="2026"')
print(f'  总数: {c.fetchone()[0]}')

# 检查team_elo_round
print('\n检查team_elo_round:')
c.execute('SELECT COUNT(*) FROM team_elo_round WHERE league_code="BUNDESLIGA2"')
print(f'  BUNDESLIGA2: {c.fetchone()[0]}条')

c.execute('SELECT COUNT(*) FROM team_elo_round WHERE league_code="G2"')
print(f'  G2: {c.fetchone()[0]}条')

# 检查2026赛季最后轮次
c.execute('SELECT MAX(round_number) FROM team_elo_round WHERE league_code="BUNDESLIGA2" AND season="2026"')
max_round = c.fetchone()[0]
print(f'\nBUNDESLIGA2 2026赛季最大轮次: {max_round}')

# 检查2026赛季最后轮次的Elo
c.execute('SELECT COUNT(*) FROM team_elo_round WHERE league_code="BUNDESLIGA2" AND season="2026" AND round_number=?', (max_round,))
print(f'该轮次Elo记录数: {c.fetchone()[0]}')

# 对比G2
c.execute('SELECT MAX(round_number) FROM team_elo_round WHERE league_code="G2" AND season="2026"')
max_round_g2 = c.fetchone()[0]
print(f'\nG2 2026赛季最大轮次: {max_round_g2}')

c.execute('SELECT COUNT(*) FROM team_elo_round WHERE league_code="G2" AND season="2026" AND round_number=?', (max_round_g2,))
print(f'该轮次Elo记录数: {c.fetchone()[0]}')

conn.close()
