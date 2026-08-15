# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 检查teams表结构
print('=== teams表结构 ===')
c.execute('PRAGMA table_info(teams)')
for col in c.fetchall():
    print(f'  {col[1]}: {col[2]}')

# 检查teams表数据
print()
print('=== teams表数据 ===')
c.execute('SELECT COUNT(*) FROM teams')
print(f'总记录数: {c.fetchone()[0]}')

# 检查teams_mapping表结构
print()
print('=== teams_mapping表结构 ===')
c.execute('PRAGMA table_info(teams_mapping)')
for col in c.fetchall():
    print(f'  {col[1]}: {col[2]}')

conn.close()
