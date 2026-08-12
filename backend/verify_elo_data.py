# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 检查2020赛季第1轮Elo
print('=== 2020赛季第1轮Elo快照（比赛后）===')
cursor.execute('''
    SELECT team_name, elo
    FROM team_elo_round
    WHERE league_code="K1" AND season="2020" AND round_number=1
    ORDER BY elo DESC
''')
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]:.1f}')

# 检查2020赛季第2轮Elo
print('\n=== 2020赛季第2轮Elo快照（比赛后）===')
cursor.execute('''
    SELECT team_name, elo
    FROM team_elo_round
    WHERE league_code="K1" AND season="2020" AND round_number=2
    ORDER BY elo DESC
''')
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]:.1f}')

# 检查2020赛季最后一轮
print('\n=== 2020赛季最后一轮Elo快照 ===')
cursor.execute('''
    SELECT MAX(round_number) FROM team_elo_round WHERE league_code="K1" AND season="2020"
''')
max_round = cursor.fetchone()[0]
print(f'最大轮次: {max_round}')

cursor.execute('''
    SELECT team_name, elo
    FROM team_elo_round
    WHERE league_code="K1" AND season="2020" AND round_number=?
    ORDER BY elo DESC
''', (max_round,))
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]:.1f}')

# 检查2021赛季第1轮的Elo（应该延续2020年的Elo）
print('\n=== 2021赛季第1轮Elo快照（延续2020）===')
cursor.execute('''
    SELECT team_name, elo
    FROM team_elo_round
    WHERE league_code="K1" AND season="2021" AND round_number=1
    ORDER BY elo DESC
''')
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]:.1f}')

conn.close()
