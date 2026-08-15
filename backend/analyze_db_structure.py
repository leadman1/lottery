import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print('=' * 70)
print('足球彩票预测系统 - 数据库结构完整分析')
print('=' * 70)

# 获取所有表
c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
tables = [t[0] for t in c.fetchall()]

for table_name in tables:
    # 获取表结构和记录数
    c.execute(f"SELECT COUNT(*) FROM {table_name}")
    count = c.fetchone()[0]
    
    c.execute(f"PRAGMA table_info({table_name})")
    cols = c.fetchall()
    
    print(f'\n[{table_name}] - {count} 条记录')
    print('-' * 50)
    
    for col in cols:
        col_name = col[1]
        col_type = col[2]
        nullable = 'NULL' if not col[3] else 'NOT NULL'
        print(f'  {col_name:<30} {col_type:<15} {nullable}')

conn.close()
