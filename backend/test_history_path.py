import sys
sys.path.insert(0, '.')
import os

# 测试路径
MAIN_DB_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "football_prediction_v2.db")
print(f"DB Path: {MAIN_DB_PATH}")
print(f"Exists: {os.path.exists(MAIN_DB_PATH)}")

import sqlite3
conn = sqlite3.connect(MAIN_DB_PATH)
c = conn.cursor()
c.execute('SELECT COUNT(*) FROM league_history_matches')
print(f"Records: {c.fetchone()[0]}")
conn.close()
