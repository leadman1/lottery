# -*- coding: utf-8 -*-
"""
检查G2数据
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('检查G2数据:')
print()

# team_season_stats
c.execute('SELECT league_code, season, COUNT(*) FROM team_season_stats WHERE league_code="G2" GROUP BY season')
print('team_season_stats G2:')
for r in c.fetchall():
    print(f'  {r[0]} {r[1]}: {r[2]}条')

# team_elo_current
c.execute('SELECT league_code, COUNT(*) FROM team_elo_current WHERE league_code="G2"')
print(f'team_elo_current G2: {c.fetchone()[0]}条')

# team_elo_round
c.execute('SELECT season, COUNT(*) FROM team_elo_round WHERE league_code="G2" GROUP BY season')
print('team_elo_round G2:')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]}条')

# 检查2027赛季积分榜
print()
print('2027赛季积分榜:')
c.execute('SELECT team_name, played, wins, draws, losses, goals_for, goals_against, points FROM team_season_stats WHERE league_code="G2" AND season="2027" ORDER BY points DESC LIMIT 5')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]}场 {r[2]}胜{r[3]}平{r[4]}负 进{r[5]}失{r[6]} {r[7]}分')

conn.close()
