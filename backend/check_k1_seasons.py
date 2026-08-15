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

# 查看所有表
print("\n【所有表】")
c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
for r in c.fetchall():
    print(f"  {r[0]}")

# 检查history_kleague表 - 赛季分布
print("\n【history_kleague表 - 赛季分布】")
c.execute("SELECT season, COUNT(*) FROM history_kleague GROUP BY season ORDER BY season")
for r in c.fetchall():
    print(f"  {r[0]}赛季: {r[1]}场")

# 检查是否存在league_seasons表
print("\n【检查league_seasons表】")
c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%season%'")
season_tables = [r[0] for r in c.fetchall()]
print(f"  找到: {season_tables}")

if 'league_seasons' in season_tables:
    print("\n【league_seasons表内容】")
    c.execute("SELECT * FROM league_seasons WHERE league_code='K1' ORDER BY season DESC LIMIT 20")
    rows = c.fetchall()
    if rows:
        c.execute("PRAGMA table_info(league_seasons)")
        cols = [r[1] for r in c.fetchall()]
        print(f"  列: {cols}")
        for r in rows:
            print(f"  {r}")
    else:
        print("  没有K1联赛的数据")

conn.close()
print("\n" + "=" * 70)
