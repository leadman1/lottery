# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 检查2025赛季第18轮和第7轮数据（验证是否保持原始数据）
print('=== 2025赛季第18轮数据 ===')
cursor.execute('''
    SELECT round_name, match_date, home_team, away_team, home_score, away_score
    FROM league_match
    WHERE league_code='K1' AND season='2025' AND round_name='第18轮'
    ORDER BY match_date
''')
for row in cursor.fetchall():
    print(f'  {row[0]} | {row[1]} | {row[2]} vs {row[3]} | {row[4]}-{row[5]}')

print('\n=== 2025赛季第7轮数据 ===')
cursor.execute('''
    SELECT round_name, match_date, home_team, away_team, home_score, away_score
    FROM league_match
    WHERE league_code='K1' AND season='2025' AND round_name='第7轮'
    ORDER BY match_date
''')
for row in cursor.fetchall():
    print(f'  {row[0]} | {row[1]} | {row[2]} vs {row[3]} | {row[4]}-{row[5]}')

# 检查2025赛季所有轮次（按日期排序）
print('\n=== 2025赛季所有轮次（按日期）===')
cursor.execute('''
    SELECT DISTINCT round_name, match_date
    FROM league_match
    WHERE league_code='K1' AND season='2025'
    ORDER BY match_date
''')
for row in cursor.fetchall():
    print(f'  {row[1]} | {row[0]}')

conn.close()
