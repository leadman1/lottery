# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== 创建赛季记录 ===')

# 创建赛季记录
c.execute('''
    INSERT OR IGNORE INTO league_season (league_code, season, is_current)
    SELECT DISTINCT league_code, season, 0 FROM history_kleague WHERE league_code='K1'
''')
conn.commit()

c.execute('SELECT COUNT(*) FROM league_season WHERE league_code=?', ('K1',))
print(f'league_season K1: {c.fetchone()[0]}个赛季')

# 显示所有赛季
c.execute('SELECT season FROM league_season WHERE league_code=? ORDER BY season', ('K1',))
print('赛季列表:', [r[0] for r in c.fetchall()])

conn.close()
print('\n赛季记录创建完成!')
