# -*- coding: utf-8 -*-
"""
验证积分榜+Elo关联查询
"""
import sqlite3
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print("=" * 60)
print("积分榜 + Elo 关联查询验证")
print("=" * 60)

# 2020赛季第1轮
print("\n【2020赛季第1轮 积分榜 + Elo】")
c.execute('''
    SELECT s.position, s.team_name, s.points, e.elo
    FROM team_season_stats s
    LEFT JOIN team_elo_round e ON s.team_name = e.team_name 
        AND s.season = e.season AND s.round_number = e.round_number
        AND e.league_code = 'K1'
    WHERE s.league_code = 'K1' AND s.season = '2020' AND s.round_number = 1
    ORDER BY s.position
    LIMIT 10
''')
print("  排名  球队              积分  Elo")
print("  " + "-" * 35)
for r in c.fetchall():
    elo_str = f"{r[3]:.0f}" if r[3] else "-"
    print(f"  #{r[0]:<2}  {r[1]:<12}  {r[2]:>3}分  {elo_str}")

# 2026赛季最新轮
print("\n【2026赛季最新轮 积分榜 + Elo】")
c.execute('SELECT MAX(round_number) FROM team_season_stats WHERE league_code="K1" AND season="2026"')
max_round = c.fetchone()[0]
print(f"  (第{max_round}轮)")
c.execute('''
    SELECT s.position, s.team_name, s.points, e.elo
    FROM team_season_stats s
    LEFT JOIN team_elo_round e ON s.team_name = e.team_name 
        AND s.season = e.season AND s.round_number = e.round_number
        AND e.league_code = 'K1'
    WHERE s.league_code = 'K1' AND s.season = '2026' AND s.round_number = ?
    ORDER BY s.position
    LIMIT 10
''', (max_round,))
print("  排名  球队              积分  Elo")
print("  " + "-" * 35)
for r in c.fetchall():
    elo_str = f"{r[3]:.0f}" if r[3] else "-"
    print(f"  #{r[0]:<2}  {r[1]:<12}  {r[2]:>3}分  {elo_str}")

conn.close()
print("\n" + "=" * 60)
