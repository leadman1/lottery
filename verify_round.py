# -*- coding: utf-8 -*-
import sqlite3

conn = sqlite3.connect(r'database/K联赛/history.db')
cursor = conn.cursor()

# 检查round列
cursor.execute('SELECT round, COUNT(*) FROM matches WHERE season="2026" GROUP BY round ORDER BY round LIMIT 20')
rows = cursor.fetchall()
print('2026 season round distribution:')
for row in rows:
    print('  Round %s: %d matches' % (row[0], row[1]))

print()

# 检查2020赛季
cursor.execute('SELECT round, COUNT(*) FROM matches WHERE season="2020" GROUP BY round ORDER BY round LIMIT 20')
rows = cursor.fetchall()
print('2020 season round distribution:')
for row in rows:
    print('  Round %s: %d matches' % (row[0], row[1]))

conn.close()
