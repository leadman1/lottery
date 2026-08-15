# -*- coding: utf-8 -*-
"""
检查J1 Elo数据问题
"""
import sqlite3
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print("=" * 60)
print("检查J1 Elo数据")
print("=" * 60)

# 1. team_elo_current表
print("\n【1. team_elo_current J1数据】")
c.execute("SELECT COUNT(*) FROM team_elo_current WHERE league_code='J1'")
print(f"   记录数: {c.fetchone()[0]}")

# 2. team_elo_round表
print("\n【2. team_elo_round J1数据】")
c.execute("SELECT season, COUNT(*) FROM team_elo_round WHERE league_code='J1' GROUP BY season ORDER BY season")
for r in c.fetchall():
    print(f"   {r[0]}赛季: {r[1]}条")

# 3. 检查team_elo_current表结构
print("\n【3. team_elo_current表结构】")
c.execute("PRAGMA table_info(team_elo_current)")
for r in c.fetchall():
    print(f"   {r}")

# 4. team_elo_current表内容样本
print("\n【4. team_elo_current内容样本】")
c.execute("SELECT league_code, team_name, elo_rating FROM team_elo_current LIMIT 5")
for r in c.fetchall():
    print(f"   {r[0]}: {r[1]} = {r[2]}")

# 5. 检查get_elo_ranking API逻辑
print("\n【5. 检查问题】")
# team_elo_current表使用什么联赛代码？
c.execute("SELECT DISTINCT league_code FROM team_elo_current")
codes = [r[0] for r in c.fetchall()]
print(f"   team_elo_current中的联赛代码: {codes}")

# team_elo_round中的J1数据
c.execute("SELECT DISTINCT team_name, elo FROM team_elo_round WHERE league_code='J1' AND season='2026' ORDER BY elo DESC LIMIT 5")
print("\n   2026赛季J1 Elo最高5队:")
for r in c.fetchall():
    print(f"   {r[0]}: {r[1]}")

conn.close()
print("\n" + "=" * 60)
