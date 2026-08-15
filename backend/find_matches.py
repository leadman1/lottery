# -*- coding: utf-8 -*-
"""查找待预测比赛"""
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 查找今天或最近的比赛
c.execute('''
    SELECT id, home_team, away_team, match_date, match_time 
    FROM matches 
    WHERE match_date >= date('now')
    ORDER BY match_date, match_time
    LIMIT 5
''')
print('待预测比赛:')
for row in c.fetchall():
    print(f'  ID={row[0]}: {row[1]} vs {row[2]} ({row[3]} {row[4]})')

# 如果没有，找最近的比赛
c.execute('''
    SELECT id, home_team, away_team, match_date, match_time, status
    FROM matches 
    ORDER BY match_date DESC, match_time DESC
    LIMIT 5
''')
print('\n最近比赛:')
for row in c.fetchall():
    print(f'  ID={row[0]}: {row[1]} vs {row[2]} ({row[3]} {row[4]}) status={row[5]}')

conn.close()
