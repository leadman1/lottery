import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print("=" * 70)
print("K联赛Elo数据完整验证")
print("=" * 70)

# 1. team_elo_round 表统计
print("\n【1. team_elo_round 表统计】")
c.execute("""
    SELECT season, 
           COUNT(DISTINCT round_number) as rounds, 
           COUNT(*) as records
    FROM team_elo_round
    WHERE league_code = 'KLEAGUE'
    GROUP BY season
    ORDER BY season
""")
total_seasons = 0
total_records = 0
for r in c.fetchall():
    print(f"  {r[0]}赛季: {r[1]}轮, {r[2]}条记录")
    total_seasons += 1
    total_records += r[2]
print(f"  总计: {total_seasons}个赛季, {total_records}条记录")

# 2. 历史表Elo字段统计
print("\n【2. 各赛季Elo填充情况】")
c.execute("""
    SELECT season, 
           COUNT(*) as total,
           SUM(CASE WHEN home_elo_before IS NOT NULL THEN 1 ELSE 0 END) as filled
    FROM history_kleague 
    GROUP BY season
    ORDER BY season
""")
for r in c.fetchall():
    pct = r[2]/r[1]*100 if r[1] > 0 else 0
    print(f"  {r[0]}赛季: {r[2]}/{r[1]} ({pct:.0f}%)")

# 3. 查看2025和2026赛季第1轮Elo对比
print("\n【3. 2025→2026赛季过渡验证】")
c.execute("""
    SELECT t.team_name, 
           t2025.elo as elo_2025_round1,
           t2025_end.elo as elo_2025_end,
           t2026.elo as elo_2026_round1,
           t2026_end.elo as elo_2026_end
    FROM (SELECT DISTINCT team_name FROM team_elo_round WHERE league_code='KLEAGUE' AND season='2025') t
    LEFT JOIN team_elo_round t2025 ON t.team_name=t2025.team_name AND t2025.season='2025' AND t2025.round_number=1
    LEFT JOIN team_elo_round t2025_end ON t.team_name=t2025_end.team_name AND t2025_end.season='2025' AND t2025_end.round_number=(SELECT MAX(round_number) FROM team_elo_round WHERE season='2025')
    LEFT JOIN team_elo_round t2026 ON t.team_name=t2026.team_name AND t2026.season='2026' AND t2026.round_number=1
    LEFT JOIN team_elo_round t2026_end ON t.team_name=t2026_end.team_name AND t2026_end.season='2026' AND t2026_end.round_number=(SELECT MAX(round_number) FROM team_elo_round WHERE season='2026')
    ORDER BY t2026_end.elo DESC NULLS LAST
    LIMIT 10
""")
print("  球队              2025末Elo  回归后   2026首轮  2026末Elo")
print("  " + "-" * 55)
for r in c.fetchall():
    if r[2]:  # 只显示有数据的
        regression = round(r[2] * 0.9 + 1500 * 0.1, 1)
        print(f"  {r[0]:<15} {r[2]:>7.0f}  {regression:>7.0f}  {r[3] if r[3] else '-':>7}  {r[4] if r[4] else '-':>7}")

conn.close()
print("\n" + "=" * 70)
print("验证完成！")
print("=" * 70)
