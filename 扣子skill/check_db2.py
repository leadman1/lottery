import sqlite3
import sys
import os

sys.stdout.reconfigure(encoding='utf-8')

# Check all db files in data folder
data_dir = r'e:\AI编程\彩票系统V1.0（qoder）\扣子skill\data'

for file in os.listdir(data_dir):
    if file.endswith('.db'):
        filepath = os.path.join(data_dir, file)
        print(f"\n=== {file} ({os.path.getsize(filepath)} bytes) ===")
        
        try:
            conn = sqlite3.connect(filepath)
            cursor = conn.cursor()
            
            # Get all tables
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = cursor.fetchall()
            
            if not tables:
                print("No tables found")
            else:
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
                        cursor.execute(f"SELECT * FROM {table_name} LIMIT 2")
                        samples = cursor.fetchall()
                        print(f"Sample: {samples}")
            
            conn.close()
        except Exception as e:
            print(f"Error: {e}")
