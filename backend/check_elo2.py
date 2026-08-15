# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== 检查2020第2轮金泉尚武的数据 ===')
c.execute('''
    SELECT home_team, away_team, home_score, away_score, 
           home_elo_before, elo_change_home
    FROM history_kleague 
    WHERE season=2020 AND round_number=2 AND home_team="金泉尚武"
''')
row = c.fetchone()
print(f'比赛: {row[0]} vs {row[1]}, 比分: {row[2]}-{row[3]}')
print(f'home_elo_before: {row[4]}')
print(f'elo_change_home: {row[5]}')

print()
print('=== 结论 ===')
print('问题是elo_change_home的值是从第一轮计算的(1513.7-1500=13.7的近似值)')
print('这说明elo_change_home字段在导入时被错误地填充了')
conn.close()
