# -*- coding: utf-8 -*-
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== K1数据验证 ===')

# league_match
c.execute('SELECT COUNT(*) FROM league_match WHERE league_code=?', ('K1',))
print('league_match: {} 条'.format(c.fetchone()[0]))

# team_elo_round
c.execute('SELECT COUNT(*) FROM team_elo_round WHERE league_code=?', ('K1',))
print('team_elo_round: {} 条'.format(c.fetchone()[0]))

# team_season_stats
c.execute('SELECT COUNT(*) FROM team_season_stats WHERE league_code=?', ('K1',))
print('team_season_stats: {} 条'.format(c.fetchone()[0]))

# 赛季列表
c.execute('SELECT DISTINCT season FROM league_match WHERE league_code=? ORDER BY season', ('K1',))
print('赛季: {}'.format([r[0] for r in c.fetchall()]))

conn.close()
