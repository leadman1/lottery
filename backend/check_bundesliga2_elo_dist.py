# -*- coding: utf-8 -*-
"""
检查BUNDESLIGA2 Elo数据分布
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('检查BUNDESLIGA2 Elo数据分布:')
print('=' * 60)

# 检查每轮的记录数
c.execute('''
    SELECT round_number, COUNT(*) as cnt 
    FROM team_elo_round 
    WHERE league_code="BUNDESLIGA2" AND season="2026" 
    GROUP BY round_number 
    ORDER BY round_number
''')
print('2026赛季每轮Elo记录数:')
for r in c.fetchall():
    print(f'  第{r[0]}轮: {r[1]}条')

# 检查正常轮次和附加赛的分布
print()
print('正常轮次(1-38)记录数:')
c.execute('SELECT COUNT(*) FROM team_elo_round WHERE league_code="BUNDESLIGA2" AND season="2026" AND round_number BETWEEN 1 AND 38')
print(f'  {c.fetchone()[0]}条')

print('附加赛(3500+)记录数:')
c.execute('SELECT COUNT(*) FROM team_elo_round WHERE league_code="BUNDESLIGA2" AND season="2026" AND round_number >= 3500')
print(f'  {c.fetchone()[0]}条')

conn.close()
