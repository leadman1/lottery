# -*- coding: utf-8 -*-
import sqlite3

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 查看league_match表结构
c.execute("PRAGMA table_info(league_match)")
cols = c.fetchall()
print('league_match表结构:')
for col in cols:
    print('  {}: {}'.format(col[1], col[2]))

# 查看现有联赛
c.execute('SELECT DISTINCT league_code FROM league_match')
codes = [r[0] for r in c.fetchall()]
print('\n已有联赛: {}'.format(codes))

conn.close()
