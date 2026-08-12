"""
更新team_elo_round表，添加season列
"""
import sqlite3
import os

db_path = 'football_prediction_v2.db'
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 检查当前表结构
cursor.execute("PRAGMA table_info(team_elo_round)")
columns = cursor.fetchall()
print("=== 当前表结构 ===")
for col in columns:
    print(f"  {col[1]}: {col[2]}")

# 检查是否有season列
has_season = any(col[1] == 'season' for col in columns)

if not has_season:
    print("\n添加season列...")
    cursor.execute("ALTER TABLE team_elo_round ADD COLUMN season VARCHAR(20)")
    conn.commit()
    print("season列已添加")
else:
    print("\nseason列已存在")

# 验证
cursor.execute("PRAGMA table_info(team_elo_round)")
columns = cursor.fetchall()
print("\n=== 更新后表结构 ===")
for col in columns:
    print(f"  {col[1]}: {col[2]}")

conn.close()
