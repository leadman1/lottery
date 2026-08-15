"""
迁移：为 parlay_records 表添加 period 字段
"""
import sqlite3

DB_PATH = r"e:\AI编程\彩票系统V1.0（qoder）\backend\football_prediction_v2.db"

def migrate():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 检查 period 列是否存在
    cursor.execute("PRAGMA table_info(parlay_records)")
    columns = [col[1] for col in cursor.fetchall()]
    
    if 'period' not in columns:
        print("[1/2] Adding period column...")
        cursor.execute("ALTER TABLE parlay_records ADD COLUMN period VARCHAR(20)")
        conn.commit()
        print("[OK] period column added")
    else:
        print("[SKIP] period column already exists")
    
    # 检查 period_index 列是否存在
    if 'period_index' not in columns:
        print("[2/2] Adding period_index column...")
        cursor.execute("ALTER TABLE parlay_records ADD COLUMN period_index INTEGER DEFAULT 1")
        conn.commit()
        print("[OK] period_index column added")
    else:
        print("[SKIP] period_index column already exists")
    
    conn.close()
    print("Migration completed!")

if __name__ == "__main__":
    migrate()
