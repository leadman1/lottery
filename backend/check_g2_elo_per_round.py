# -*- coding: utf-8 -*-
"""
检查G2每轮Elo记录数
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('检查G2每轮Elo记录数:')
print('=' * 60)

# 检查2026赛季每轮的记录数
c.execute('''
    SELECT round_number, COUNT(*) as cnt 
    FROM team_elo_round 
    WHERE league_code="G2" AND season="2026" 
    GROUP BY round_number 
    ORDER BY round_number
    LIMIT 20
''')
print('2026赛季每轮Elo记录数:')
for r in c.fetchall():
    print(f'  第{r[0]}轮: {r[1]}条')

# 检查有多少支球队
c.execute('SELECT COUNT(DISTINCT team_name) FROM team_elo_round WHERE league_code="G2" AND season="2026"')
print(f'\n2026赛季球队数: {c.fetchone()[0]}')

# 检查历史表每轮的记录数
c.execute('''
    SELECT round_number, COUNT(*) as cnt 
    FROM history_g2 
    WHERE season="2026" 
    GROUP BY round_number 
    ORDER BY round_number
    LIMIT 10
''')
print('\n2026赛季历史表每轮比赛数:')
for r in c.fetchall():
    print(f'  第{r[0]}轮: {r[1]}场')

conn.close()
