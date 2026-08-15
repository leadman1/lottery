# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== 检查team_elo_round表2026年数据 ===')
c.execute('SELECT COUNT(*) FROM team_elo_round WHERE league_code="K1" AND season="2026"')
print(f'总记录数: {c.fetchone()[0]}')

c.execute('SELECT MIN(round_number), MAX(round_number) FROM team_elo_round WHERE league_code="K1" AND season="2026"')
min_r, max_r = c.fetchone()
print(f'轮次范围: {min_r} ~ {max_r}')

c.execute('''
    SELECT COUNT(*) FROM team_elo_round
    WHERE league_code="K1" AND season="2026" AND round_number=33
''')
print(f'第33轮记录数: {c.fetchone()[0]}')

c.execute('''
    SELECT team_name, elo FROM team_elo_round
    WHERE league_code="K1" AND season="2026" AND round_number=33
    ORDER BY elo DESC
    LIMIT 12
''')
print('\n第33轮ELO:')
for row in c.fetchall():
    print(f'  {row[0]}: {row[1]}')

# 检查history_kleague第33轮数据
print()
print('=== history_kleague第33轮数据 ===')
c.execute('''
    SELECT home_team, away_team, home_score, away_score
    FROM history_kleague
    WHERE season=2026 AND round_number=33
''')
for row in c.fetchall():
    print(f'  {row[0]} vs {row[1]}: {row[2]}-{row[3]}')

conn.close()
