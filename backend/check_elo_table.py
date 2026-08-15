import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print("team_elo_round 表结构:")
c.execute("PRAGMA table_info(team_elo_round)")
for col in c.fetchall():
    print(f"  {col[1]}: {col[2]}")

conn.close()
