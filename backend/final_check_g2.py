# -*- coding: utf-8 -*-
"""
最终检查G2数据
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('检查G2 team_elo_current:')
c.execute('SELECT COUNT(*) FROM team_elo_current WHERE league_code="G2"')
print(f'记录数: {c.fetchone()[0]}')

print()
print('Elo排行前5:')
c.execute('SELECT team_name, elo_rating FROM team_elo_current WHERE league_code="G2" ORDER BY elo_rating DESC LIMIT 5')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]}')

print()
print('2026赛季积分榜前5:')
c.execute('''
    SELECT team_name, played, wins, draws, losses, goals_for, goals_against, points 
    FROM team_season_stats 
    WHERE league_code="G2" AND season="2026" 
    ORDER BY points DESC 
    LIMIT 5
''')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]}场 {r[2]}胜{r[3]}平{r[4]}负 进{r[5]}失{r[6]} {r[7]}分')

conn.close()
