# -*- coding: utf-8 -*-
"""
修复 team_elo_round 联赛代码不一致问题
KLEAGUE -> K1
"""
import sqlite3
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print("=" * 70)
print("修复 team_elo_round 联赛代码")
print("=" * 70)

# 1. 查看当前状态
print("\n【1. 更新前】")
c.execute("SELECT league_code, COUNT(*) FROM team_elo_round GROUP BY league_code ORDER BY league_code")
for r in c.fetchall():
    print(f"   {r[0]}: {r[1]}条")

# 2. 更新 KLEAGUE -> K1
print("\n【2. 更新 KLEAGUE -> K1】")
c.execute("UPDATE team_elo_round SET league_code='K1' WHERE league_code='KLEAGUE'")
updated = c.rowcount
print(f"   更新了 {updated} 条记录")
conn.commit()

# 3. 验证结果
print("\n【3. 更新后】")
c.execute("SELECT league_code, COUNT(*) FROM team_elo_round GROUP BY league_code ORDER BY league_code")
for r in c.fetchall():
    print(f"   {r[0]}: {r[1]}条")

# 4. 检查K1联赛数据
print("\n【4. K1联赛Elo数据详情】")
c.execute("""
    SELECT season, COUNT(DISTINCT round_number) as rounds, COUNT(*) as records
    FROM team_elo_round
    WHERE league_code = 'K1'
    GROUP BY season
    ORDER BY season
""")
for r in c.fetchall():
    print(f"   {r[0]}赛季: {r[1]}轮, {r[2]}条记录")

conn.close()
print("\n" + "=" * 70)
print("修复完成！")
print("=" * 70)
