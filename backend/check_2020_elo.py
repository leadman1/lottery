# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== 检查2020年K联赛ELO数据 ===')
print()

# 检查2020年第一轮比赛
print('【1. 2020年第一轮比赛】')
c.execute('''
    SELECT id, match_date, home_team, away_team, home_score, away_score,
           home_elo_before, away_elo_before, home_elo_after, away_elo_after,
           elo_change_home
    FROM history_kleague 
    WHERE season=2020 AND round_number=1
    ORDER BY match_date
    LIMIT 10
''')
cols = [d[0] for d in c.description]
print(f'字段: {cols}')
print()
for row in c.fetchall():
    print(f'{row[1]} {row[2]} vs {row[3]}: {row[4]}-{row[5]}')
    print(f'  ELO变化: 主队 {row[6]:.1f} → {row[8]:.1f} (变化{row[10]:.1f})')
    print(f'          客队 {row[7]:.1f} → {row[9]:.1f} (变化{-row[10]:.1f})')

# 检查team_elo_round表
print()
print('【2. team_elo_round表2020年第1轮】')
c.execute('''
    SELECT team_name, elo FROM team_elo_round
    WHERE league_code="K1" AND season="2020" AND round_number=1
    ORDER BY elo DESC
''')
for row in c.fetchall():
    print(f'  {row[0]}: {row[1]:.1f}')

# 检查2020年第2轮
print()
print('【3. 2020年第2轮比赛】')
c.execute('''
    SELECT match_date, home_team, away_team, home_score, away_score,
           home_elo_before, away_elo_before, elo_change_home
    FROM history_kleague 
    WHERE season=2020 AND round_number=2
    ORDER BY match_date
    LIMIT 5
''')
for row in c.fetchall():
    print(f'{row[0]} {row[1]} vs {row[2]}: {row[3]}-{row[4]}')
    print(f'  ELO: 主队 {row[5]:.1f} → ? (变化{row[6]:.1f})')

conn.close()
