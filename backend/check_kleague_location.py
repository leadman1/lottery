# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== K联赛历史数据存储位置 ===')
print()
print('主数据库: backend/football_prediction_v2.db')
print('表名: history_kleague')
print()

c.execute("SELECT COUNT(*) FROM history_kleague")
print(f'总比赛数: {c.fetchone()[0]}条')

c.execute("SELECT MIN(season), MAX(season) FROM history_kleague")
r = c.fetchone()
print(f'赛季范围: {r[0]} - {r[1]}')

print()
print('各赛季数据量:')
c.execute("SELECT season, COUNT(*) FROM history_kleague GROUP BY season ORDER BY season")
for row in c.fetchall():
    print(f'  {row[0]}赛季: {row[1]}场')

print()
print('原始数据源:')
print('  - database/K联赛/kleague.db (3603场比赛 + odds表)')
print('  - database/K联赛/history.db (3809场比赛，有赔率数据)')

conn.close()
