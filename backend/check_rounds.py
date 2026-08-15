# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== 检查各赛季轮次分布 ===\n')

c.execute('''
    SELECT season, round_number, COUNT(*) as cnt
    FROM history_kleague
    WHERE league_code = 'K1'
    GROUP BY season, round_number
    ORDER BY season, round_number
''')

current_season = None
for row in c.fetchall():
    season, round_num, cnt = row
    if season != current_season:
        print(f'\n【{season}赛季】')
        current_season = season
    print(f'  第{round_num}轮: {cnt}场')

conn.close()
