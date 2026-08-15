# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()
c.execute('''
    SELECT team_name, elo FROM team_elo_round 
    WHERE league_code="K1" AND season="2026" AND round_number=21
    ORDER BY elo DESC
    LIMIT 5
''')
print('K联赛2026第21轮ELO排名:')
for row in c.fetchall():
    print(f'  {row[0]}: {row[1]}')

# 检查team_elo_round表中K1 2026的数据
c.execute('SELECT COUNT(*) FROM team_elo_round WHERE league_code="K1" AND season="2026"')
print(f'\nK联赛2026 ELO记录数: {c.fetchone()[0]}')

conn.close()
