import sqlite3
import pandas as pd

# 检查现有历史数据库的结构
ucl_path = r"e:\AI编程\彩票系统V1.0（qoder）\database\欧冠\ucl.db"

conn = sqlite3.connect(ucl_path)
cursor = conn.cursor()

# 获取表列表
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print("Tables:", [t[0] for t in tables])

# 检查matches表结构
cursor.execute("PRAGMA table_info(matches)")
columns = cursor.fetchall()
print("\nMatches table columns:")
for col in columns:
    print(f"  {col[1]} ({col[2]})")

# 检查数据示例
cursor.execute("SELECT * FROM matches LIMIT 1")
row = cursor.fetchone()
if row:
    print("\nSample row:", row)

conn.close()
