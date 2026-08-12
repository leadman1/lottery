# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 检查2020赛季前几场比赛的原始数据
print('=== 2020赛季前10场比赛 ===')
cursor.execute('''
    SELECT id, round_number, round_name, match_date, home_team, away_team, home_score, away_score
    FROM league_match
    WHERE league_code='K1' AND season='2020'
    ORDER BY match_date
    LIMIT 10
''')
for row in cursor.fetchall():
    print(f'ID:{row[0]} | 轮次:{row[1]} | {row[2]} | {row[3]} | {row[4]} vs {row[5]} | {row[6]}-{row[7]}')

# 检查各赛季轮次分布
print('\n=== 各赛季轮次分布 ===')
cursor.execute('''
    SELECT season, round_name, COUNT(*) as cnt
    FROM league_match
    WHERE league_code='K1'
    GROUP BY season, round_name
    ORDER BY season, round_name
    LIMIT 30
''')
for row in cursor.fetchall():
    print(f'{row[0]} - {row[1]}: {row[2]}场')

conn.close()
