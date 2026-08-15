# -*- coding: utf-8 -*-
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()
c.execute('SELECT match_id, home_team, away_team FROM league_match WHERE league_code=? AND season=? LIMIT 3', ('K1', '2026'))
for r in c.fetchall():
    print(r)
conn.close()
