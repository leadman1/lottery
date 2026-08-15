import sys
sys.path.insert(0, '.')
import os
import sqlite3

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(PROJECT_ROOT, 'football_prediction_v2.db')
print(f"DB Path: {DB_PATH}")
print(f"Exists: {os.path.exists(DB_PATH)}")

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

# 检查表
c.execute("SELECT name FROM sqlite_master WHERE type='table'")
print("Tables:", [t[0] for t in c.fetchall()])

# 检查league_history_matches
c.execute("SELECT COUNT(*) FROM league_history_matches")
print("league_history_matches count:", c.fetchone()[0])

# 检查各联赛统计
c.execute('''
    SELECT league_code, COUNT(*) as cnt
    FROM league_history_matches
    GROUP BY league_code
    ORDER BY cnt DESC
    LIMIT 5
''')
print("\nTop 5 leagues:")
for row in c.fetchall():
    print(f"  {row[0]}: {row[1]} records")

conn.close()
