# -*- coding: utf-8 -*-
import sqlite3

# 检查history.db的matches表结构
conn = sqlite3.connect(r'database/K联赛/history.db')
cursor = conn.cursor()

cursor.execute('PRAGMA table_info(matches)')
cols = cursor.fetchall()
print('Columns in history.db matches table (A, B, C...):')
for i, c in enumerate(cols):
    print('  %s: %s' % (chr(65+i), c[1]))

# 检查是否有round列
has_round = any(c[1] == 'round' for c in cols)
print()
print('Has round column:', has_round)

# 检查2020赛季数据的round值
cursor.execute('SELECT round, COUNT(*) FROM matches WHERE season="2020" GROUP BY round LIMIT 20')
rows = cursor.fetchall()
print()
print('2020 season round distribution:')
for row in rows:
    print('  Round %s: %d matches' % (row[0], row[1]))

conn.close()
