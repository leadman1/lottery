"""检查数据库中的所有表"""
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 列出所有表
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print('所有数据表:')
for t in tables:
    name = t[0]
    try:
        cursor.execute(f'SELECT COUNT(*) FROM [{name}]')
        count = cursor.fetchone()[0]
        print(f'  {name}: {count}条')
    except:
        print(f'  {name}: (无法统计)')

conn.close()
