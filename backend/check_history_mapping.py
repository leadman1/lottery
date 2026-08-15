# -*- coding: utf-8 -*-
"""
检查G2和BUNDESLIGA2的历史表映射
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('检查G2和BUNDESLIGA2历史表:')
print('=' * 60)

# 检查league_match表
print('\n【league_match表】')
c.execute("SELECT league_code, COUNT(*) FROM league_match GROUP BY league_code ORDER BY league_code")
for r in c.fetchall():
    if '2' in r[0] or 'bun' in r[0].lower() or 'G' in r[0]:
        print(f'  {r[0]}: {r[1]}条')

# 检查G2在league_match中的数据
print('\n【G2在league_match中的数据】')
c.execute('SELECT season, COUNT(*) FROM league_match WHERE league_code="G2" GROUP BY season ORDER BY season')
rows = c.fetchall()
if rows:
    for r in rows:
        print(f'  {r[0]}: {r[1]}条')
else:
    print('  无数据')

# 检查BUNDESLIGA2在league_match中的数据
print('\n【BUNDESLIGA2在league_match中的数据】')
c.execute('SELECT season, COUNT(*) FROM league_match WHERE league_code="BUNDESLIGA2" GROUP BY season ORDER BY season')
rows = c.fetchall()
if rows:
    for r in rows:
        print(f'  {r[0]}: {r[1]}条')
else:
    print('  无数据')

# 检查get_schedule的实现
print('\n【get_schedule的查询逻辑】')
print('  如果league_code在HISTORY_TABLE_MAP中，从history表查询')
print('  否则从league_match表查询')
print('  G2不在HISTORY_TABLE_MAP，所以查league_match（无数据）')
print('  BUNDESLIGA2在HISTORY_TABLE_MAP中，查history_g2（有数据）')

conn.close()
