# -*- coding: utf-8 -*-
import sqlite3

conn = sqlite3.connect(r'database/K联赛/kleague.db')
cursor = conn.cursor()

# 获取表列表
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print('Tables:', [t[0] for t in tables])

# 获取列名
cursor.execute('PRAGMA table_info(matches)')
cols = cursor.fetchall()
print()
print('Columns (A, B, C...):')
for i, c in enumerate(cols):
    print('  %s: %s' % (chr(65+i), c[1]))

# 查看数据示例
cursor.execute('SELECT * FROM matches LIMIT 3')
rows = cursor.fetchall()
print()
print('Sample data:')
for row in rows:
    print(row)

conn.close()
