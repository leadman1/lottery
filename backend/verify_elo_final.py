# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 检查2020赛季第1轮Elo（应该是初始值1500）
print('=== 2020赛季第1轮Elo（比赛后）===')
cursor.execute('''
    SELECT team_name, elo
    FROM team_elo_round
    WHERE league_code="K1" AND season="2020" AND round_number=1
    ORDER BY elo DESC
''')
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]:.1f}')

# 检查2021赛季第1轮Elo（延续2020年）
print('\n=== 2021赛季第1轮Elo（延续2020）===')
cursor.execute('''
    SELECT team_name, elo
    FROM team_elo_round
    WHERE league_code="K1" AND season="2021" AND round_number=1
    ORDER BY elo DESC
    LIMIT 15
''')
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]:.1f}')

# 检查2025赛季前几轮的Elo
print('\n=== 2025赛季前5轮Elo ===')
for rn in range(1, 6):
    print(f'\n第{rn}轮:')
    cursor.execute('''
        SELECT team_name, elo
        FROM team_elo_round
        WHERE league_code="K1" AND season="2025" AND round_number=?
        ORDER BY elo DESC
        LIMIT 5
    ''', (rn,))
    for row in cursor.fetchall():
        print(f'  {row[0]}: {row[1]:.1f}')

# 检查当前Elo排名
print('\n=== 当前Elo排名 ===')
cursor.execute('''
    SELECT team_name, elo_rating
    FROM team_elo_current
    WHERE league_code="K1"
    ORDER BY elo_rating DESC
''')
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]:.1f}')

conn.close()
