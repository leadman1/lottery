# -*- coding: utf-8 -*-
import sqlite3

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 检查特殊联赛的round_name
print('=== 检查杯赛round_name ===')
for league in ['UCL', 'UEL', 'CHAMPIONSHIP', 'LIGUE2']:
    c.execute('''
        SELECT DISTINCT round_name 
        FROM league_match 
        WHERE league_code=? AND round_name IS NOT NULL
        ORDER BY round_name
    ''', (league,))
    names = [r[0] for r in c.fetchall()]
    print('{}: {}'.format(league, names[:10]))

# 检查K联赛的冠军组/保级组
print('\n=== 检查K联赛特殊轮次 ===')
c.execute('''
    SELECT DISTINCT round_name 
    FROM league_match 
    WHERE league_code='K1' AND round_name LIKE '%组%'
''')
names = [r[0] for r in c.fetchall()]
print('K1: {}'.format(names))

conn.close()
