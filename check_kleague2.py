# -*- coding: utf-8 -*-
import sqlite3

conn = sqlite3.connect(r'database/K联赛/kleague.db')
cursor = conn.cursor()

# 检查历史数据库
print("Checking history.db...")
conn2 = sqlite3.connect(r'database/K联赛/history.db')
cursor2 = conn2.cursor()

cursor2.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor2.fetchall()
print('Tables in history.db:', [t[0] for t in tables])

cursor2.execute('PRAGMA table_info(matches)')
cols = cursor2.fetchall()
print()
print('Columns in history.db (A, B, C...):')
for i, c in enumerate(cols):
    print('  %s: %s' % (chr(65+i), c[1]))

# 检查round列是否有数据
cursor2.execute('SELECT COUNT(*) FROM matches WHERE round IS NOT NULL')
count_with_round = cursor2.fetchone()[0]
print()
print('Matches with round data:', count_with_round)

cursor2.execute('SELECT COUNT(*) FROM matches')
count_total = cursor2.fetchone()[0]
print('Total matches:', count_total)

# 查看有round的数据示例
cursor2.execute('SELECT * FROM matches WHERE round IS NOT NULL LIMIT 5')
rows = cursor2.fetchall()
print()
print('Sample data with round:')
for row in rows:
    print(row)

conn.close()
conn2.close()
