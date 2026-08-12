import sqlite3
import os

db_path = r"E:\AI编程\彩票系统V1.0（qoder）\database\K联赛\history.db"
print(f"数据库路径: {db_path}")
print(f"存在: {os.path.exists(db_path)}")

# 检查K联赛数据库所有表
conn = sqlite3.connect(db_path)
c = conn.cursor()
c.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = c.fetchall()
print('K联赛数据库表:')
for t in tables:
    print(f'  - {t[0]}')
    c.execute(f'SELECT COUNT(*) FROM {t[0]}')
    print(f'    记录数: {c.fetchone()[0]}')

conn.close()
