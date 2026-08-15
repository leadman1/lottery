# -*- coding: utf-8 -*-
"""
检查沙尔克04比赛数据
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 检查沙尔克04的比赛数
c.execute('SELECT COUNT(*) FROM history_g2 WHERE season="2026" AND (home_team="沙尔克04" OR away_team="沙尔克04")')
print(f'沙尔克04在2026赛季比赛数: {c.fetchone()[0]}')

# 检查有比分的比赛数
c.execute('SELECT COUNT(*) FROM history_g2 WHERE season="2026" AND (home_team="沙尔克04" OR away_team="沙尔克04") AND home_score IS NOT NULL')
print(f'有比分: {c.fetchone()[0]}')

# 检查积分榜中round_number
print()
print('team_season_stats中沙尔克04的记录:')
c.execute('SELECT season, round_number, played, wins, draws, losses, goals_for, goals_against, points FROM team_season_stats WHERE team_name="沙尔克04" ORDER BY season')
for r in c.fetchall():
    print(f'  {r[0]}赛季: round={r[1]}, {r[2]}场 {r[3]}胜{r[4]}平{r[5]}负 进{r[6]}失{r[7]} {r[8]}分')

conn.close()
