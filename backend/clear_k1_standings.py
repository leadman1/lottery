# -*- coding: utf-8 -*-
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()
cursor.execute("DELETE FROM team_season_stats WHERE league_code='K1'")
conn.commit()
print(f'删除了 {cursor.rowcount} 条K1积分榜记录')
conn.close()
