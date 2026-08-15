# -*- coding: utf-8 -*-
"""
检查数据库中日职相关数据
"""
import sqlite3
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print("=" * 70)
print("检查日职数据")
print("=" * 70)

# 查看J1相关表
print("\n【J1相关表】")
c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%j1%'")
for r in c.fetchall():
    print(f"  {r[0]}")

# 查看history_j1表
print("\n【history_j1 表】")
c.execute("SELECT season, COUNT(*) FROM history_j1 GROUP BY season ORDER BY season")
rows = c.fetchall()
if rows:
    for r in rows:
        print(f"  {r[0]}赛季: {r[1]}场")
else:
    print("  (空)")

# 查看league_season表中的J1
print("\n【league_season J1联赛】")
c.execute("SELECT season, league_code, league_name FROM league_season WHERE league_code='J1' ORDER BY season")
rows = c.fetchall()
if rows:
    for r in rows:
        print(f"  {r[0]}: {r[1]} {r[2]}")
else:
    print("  (空)")

# 查看所有联赛代码
print("\n【所有联赛代码】")
c.execute("SELECT DISTINCT league_code, league_name FROM league_season ORDER BY league_code")
for r in c.fetchall():
    print(f"  {r[0]}: {r[1]}")

conn.close()
print("\n" + "=" * 70)
