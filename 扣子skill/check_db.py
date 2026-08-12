import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

# Connect to kleague.db
conn = sqlite3.connect(r'e:\AI编程\彩票系统V1.0（qoder）\扣子skill\data\kleague.db')
cursor = conn.cursor()

# Get all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()

print("=== Tables in kleague.db ===")
for t in tables:
    table_name = t[0]
    print(f"\n--- {table_name} ---")
    
    # Get table info
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = cursor.fetchall()
    print(f"Columns: {[col[1] for col in columns]}")
    
    # Get row count
    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
    count = cursor.fetchone()[0]
    print(f"Rows: {count}")
    
    # Sample data
    if count > 0:
        cursor.execute(f"SELECT * FROM {table_name} LIMIT 3")
        samples = cursor.fetchall()
        print(f"Sample: {samples}")

conn.close()
