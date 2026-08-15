# -*- coding: utf-8 -*-
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 检查K1 Elo数据
c.execute('SELECT COUNT(*) FROM team_elo_round WHERE league_code=?', ('K1',))
print('K1 Elo记录数:', c.fetchone()[0])

c.execute('SELECT COUNT(DISTINCT season) FROM team_elo_round WHERE league_code=?', ('K1',))
print('K1 赛季数:', c.fetchone()[0])

# 检查K1最新赛季的Elo
c.execute('SELECT MAX(round_number) FROM team_elo_round WHERE league_code=? AND season=?', ('K1', '2026'))
print('K1 2026最大轮次:', c.fetchone()[0])

# 检查K1的season格式
c.execute('SELECT DISTINCT season FROM league_match WHERE league_code=? ORDER BY season', ('K1',))
print('K1 赛季列表:', [r[0] for r in c.fetchall()])

# 检查K1 team_elo_round的season
c.execute('SELECT DISTINCT season FROM team_elo_round WHERE league_code=? ORDER BY season', ('K1',))
print('K1 Elo赛季:', [r[0] for r in c.fetchall()])

conn.close()
