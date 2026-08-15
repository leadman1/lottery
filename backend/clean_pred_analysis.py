import sqlite3
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

db_path = r"e:\AI编程\彩票系统V1.0（qoder）\backend\football_prediction.db"

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("=== Cleaning discovery fields from prediction_analysis table ===")

# 检查表结构
cursor.execute("PRAGMA table_info(prediction_analysis)")
columns = cursor.fetchall()
print("Current columns:")
for col in columns:
    print(f"  {col[1]} ({col[2]})")

# 删除发现相关字段
discovery_cols = ['is_discovery', 'discovery_direction', 'discovery_deviation', 'discovery_odds', 'discovery_prob', 'discovery_correct']
for col_name in discovery_cols:
    try:
        cursor.execute(f"ALTER TABLE prediction_analysis DROP COLUMN {col_name}")
        print(f"  Dropped: {col_name}")
    except Exception as e:
        print(f"  {col_name}: {e}")

conn.commit()

# 验证
print("\n=== Verification ===")
cursor.execute("PRAGMA table_info(prediction_analysis)")
columns = [row[1] for row in cursor.fetchall()]
print(f"Final columns: {columns}")

conn.close()
