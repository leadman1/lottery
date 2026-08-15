# -*- coding: utf-8 -*-
import sqlite3

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 检查league_match表结构
print('=== league_match表结构 ===')
c.execute("PRAGMA table_info(league_match)")
for r in c.fetchall():
    print('  {}: {}'.format(r[1], r[2]))

# 检查UEL的team_season_stats表结构
print('\n=== team_season_stats表结构 ===')
c.execute("PRAGMA table_info(team_season_stats)")
for r in c.fetchall():
    print('  {}: {}'.format(r[1], r[2]))

conn.close()
