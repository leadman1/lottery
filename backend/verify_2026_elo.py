# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 2026年轮次分布
print('=== 2026年K联赛轮次分布 ===')
c.execute('''
    SELECT round_number, COUNT(*) as cnt, MIN(match_date), MAX(match_date)
    FROM history_kleague 
    WHERE season=2026
    GROUP BY round_number
    ORDER BY round_number
''')
for row in c.fetchall():
    rn, cnt, min_d, max_d = row
    print(f'Round {rn}: {cnt}场 ({min_d} ~ {max_d})')

# 2026最新轮次ELO
print()
c.execute('SELECT MAX(round_number) FROM history_kleague WHERE season=2026')
max_round = c.fetchone()[0]
print(f'最新轮次: {max_round}')

c.execute('''
    SELECT team_name, elo FROM team_elo_round
    WHERE league_code='K1' AND season='2026' AND round_number=?
    ORDER BY elo DESC
    LIMIT 10
''', (max_round,))
print(f'第{max_round}轮ELO排名:')
for row in c.fetchall():
    print(f'  {row[0]}: {row[1]:.1f}')

conn.close()
