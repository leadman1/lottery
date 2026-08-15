import sqlite3
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

db_path = r"e:\AI编程\彩票系统V1.0（qoder）\backend\football_prediction.db"

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("=== Cleaning discovery fields from predictions table ===")

# 删除发现相关字段
try:
    cursor.execute("ALTER TABLE predictions DROP COLUMN is_discovery")
    print("  Dropped: is_discovery")
except Exception as e:
    print(f"  is_discovery: {e}")

try:
    cursor.execute("ALTER TABLE predictions DROP COLUMN discovery_direction")
    print("  Dropped: discovery_direction")
except Exception as e:
    print(f"  discovery_direction: {e}")

try:
    cursor.execute("ALTER TABLE predictions DROP COLUMN discovery_ev")
    print("  Dropped: discovery_ev")
except Exception as e:
    print(f"  discovery_ev: {e}")

try:
    cursor.execute("ALTER TABLE predictions DROP COLUMN discovery_correct")
    print("  Dropped: discovery_correct")
except Exception as e:
    print(f"  discovery_correct: {e}")

conn.commit()

# 验证
print("\n=== Verification ===")
cursor.execute("PRAGMA table_info(predictions)")
columns = [row[1] for row in cursor.fetchall()]
print(f"Current columns: {columns}")

# 检查发现相关字段是否还存在
discovery_cols = [c for c in columns if 'discovery' in c.lower() or 'is_discovery' in c.lower()]
if discovery_cols:
    print(f"WARNING: Still have discovery columns: {discovery_cols}")
else:
    print("All discovery fields removed!")

conn.close()
