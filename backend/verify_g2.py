# -*- coding: utf-8 -*-
"""
验证德乙数据
"""
import sqlite3
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print('德乙数据验证:')
print('=' * 60)

# 赛季列表
print('赛季列表:')
c.execute('SELECT season, league_name FROM league_season WHERE league_code="G2" ORDER BY season')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]}')

# 比赛数
print()
print('各赛季比赛数:')
c.execute('SELECT season, COUNT(*) FROM history_g2 GROUP BY season ORDER BY season')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]}场')

# 积分榜样本
print()
print('2027赛季积分榜样本（前5）:')
c.execute('''
    SELECT team_name, played, wins, draws, losses, goals_for, goals_against, points
    FROM team_season_stats
    WHERE league_code="G2" AND season="2027"
    ORDER BY points DESC, goal_diff DESC
    LIMIT 5
''')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]}场 {r[2]}胜{r[3]}平{r[4]}负 进{r[5]}失{r[6]} {r[7]}分')

# Elo排行样本
print()
print('Elo排行样本（前5）:')
c.execute('SELECT team_name, elo_rating FROM team_elo_current WHERE league_code="G2" ORDER BY elo_rating DESC LIMIT 5')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]}')

conn.close()
