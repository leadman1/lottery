# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 检查2020赛季所有球队
print('=== 2020赛季所有球队 ===')
cursor.execute('''
    SELECT DISTINCT home_team
    FROM league_match
    WHERE league_code='K1' AND season='2020'
    ORDER BY home_team
''')
for row in cursor.fetchall():
    print(f'  {row[0]}')

# 检查2020赛季前10场比赛
print('\n=== 2020赛季前10场比赛 ===')
cursor.execute('''
    SELECT round_name, match_date, home_team, away_team, home_score, away_score
    FROM league_match
    WHERE league_code='K1' AND season='2020'
    ORDER BY match_date, round_number
    LIMIT 10
''')
for row in cursor.fetchall():
    print(f'{row[0]} | {row[1][:10]} | {row[2]} vs {row[3]} | {row[4]}-{row[5]}')

# 检查2021赛季球队（应该有蔚山HD和水原FC）
print('\n=== 2021赛季所有球队 ===')
cursor.execute('''
    SELECT DISTINCT home_team
    FROM league_match
    WHERE league_code='K1' AND season='2021'
    ORDER BY home_team
''')
for row in cursor.fetchall():
    print(f'  {row[0]}')

# 检查蔚山HD和水原FC是否出现
print('\n=== 检查特定球队 ===')
cursor.execute('''
    SELECT DISTINCT team_name FROM (
        SELECT home_team as team_name FROM league_match WHERE league_code='K1' AND season='2021'
        UNION
        SELECT away_team as team_name FROM league_match WHERE league_code='K1' AND season='2021'
    ) WHERE team_name LIKE '%蔚山%' OR team_name LIKE '%水原%'
''')
for row in cursor.fetchall():
    print(f'  {row[0]}')

conn.close()
