# -*- coding: utf-8 -*-
import sqlite3

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 查看各联赛数据量
c.execute('''
    SELECT league_code, COUNT(*) as cnt, COUNT(DISTINCT season) as seasons
    FROM league_match 
    GROUP BY league_code 
    ORDER BY cnt DESC
''')
print('联赛数据统计:')
for r in c.fetchall():
    print('  {}: {}场比赛, {}个赛季'.format(r[0], r[1], r[2]))

conn.close()
