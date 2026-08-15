# -*- coding: utf-8 -*-
"""
检查J1联赛数据
"""
import sqlite3
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print("=" * 70)
print("检查J1联赛数据")
print("=" * 70)

# 1. league_season
print("\n1. league_season J1:")
c.execute("SELECT season, is_current FROM league_season WHERE league_code='J1' ORDER BY season")
for r in c.fetchall():
    print(f"   {r[0]}: is_current={r[1]}")

# 2. history_j1
print("\n2. history_j1 2020赛季:")
c.execute("SELECT COUNT(*), MIN(round_number), MAX(round_number) FROM history_j1 WHERE season='2020'")
r = c.fetchone()
print(f"   总数: {r[0]}, 最小轮次: {r[1]}, 最大轮次: {r[2]}")

# 3. team_season_stats
print("\n3. team_season_stats J1 2020:")
c.execute("SELECT COUNT(*), MIN(round_number), MAX(round_number) FROM team_season_stats WHERE league_code='J1' AND season='2020'")
r = c.fetchone()
print(f"   总数: {r[0]}, 最小轮次: {r[1]}, 最大轮次: {r[2]}")

# 4. team_elo_round
print("\n4. team_elo_round J1 2020:")
c.execute("SELECT COUNT(*), MIN(round_number), MAX(round_number) FROM team_elo_round WHERE league_code='J1' AND season='2020'")
r = c.fetchone()
print(f"   总数: {r[0]}, 最小轮次: {r[1]}, 最大轮次: {r[2]}")

# 5. 第1轮比赛
print("\n5. 2020赛季第1轮比赛:")
c.execute("SELECT match_date, home_team, away_team, home_score, away_score FROM history_j1 WHERE season='2020' AND round_number=1 LIMIT 3")
for r in c.fetchall():
    print(f"   {r[0]}: {r[1]} vs {r[2]} ({r[3]}-{r[4]})")

conn.close()
print("\n" + "=" * 70)
