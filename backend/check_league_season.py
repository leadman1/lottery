# -*- coding: utf-8 -*-
"""
检查韩K联赛赛季数据
"""
import sqlite3
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print("=" * 70)
print("韩K联赛数据检查")
print("=" * 70)

# 检查 league_season 表结构
print("\n【league_season表结构】")
c.execute("PRAGMA table_info(league_season)")
cols = {r[1]: r[2] for r in c.fetchall()}
print(f"  列: {list(cols.keys())}")

# 检查K1联赛数据
print("\n【league_season表 - K1联赛】")
c.execute("SELECT * FROM league_season WHERE league_code='K1' ORDER BY season DESC")
rows = c.fetchall()
if rows:
    print(f"  记录数: {len(rows)}")
    for r in rows:
        print(f"  {r}")
else:
    print("  没有K1联赛的数据")

# 检查KLEAGUE
print("\n【league_season表 - KLEAGUE联赛】")
c.execute("SELECT * FROM league_season WHERE league_code='KLEAGUE' ORDER BY season DESC")
rows = c.fetchall()
if rows:
    print(f"  记录数: {len(rows)}")
    for r in rows:
        print(f"  {r}")
else:
    print("  没有KLEAGUE联赛的数据")

# 查看所有联赛代码
print("\n【所有联赛代码】")
c.execute("SELECT DISTINCT league_code, league_name FROM league_season ORDER BY league_code")
for r in c.fetchall():
    print(f"  {r[0]}: {r[1]}")

conn.close()
print("\n" + "=" * 70)
