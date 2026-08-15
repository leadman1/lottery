import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print("=" * 70)
print("K联赛Elo数据验证")
print("=" * 70)

# 1. team_elo_round 表统计
print("\n【1. team_elo_round 表统计】")
c.execute('''
    SELECT season, COUNT(DISTINCT round_number) as rounds, COUNT(*) as records
    FROM team_elo_round
    WHERE league_code = 'KLEAGUE'
    GROUP BY season
    ORDER BY season
''')
for r in c.fetchall():
    print(f"  {r[0]}赛季: {r[1]}轮, {r[2]}条记录")

# 2. 历史表Elo字段
print("\n【2. history_kleague Elo字段】")
c.execute("SELECT COUNT(*) FROM history_kleague WHERE home_elo_before IS NOT NULL")
filled = c.fetchone()[0]
c.execute("SELECT COUNT(*) FROM history_kleague")
total = c.fetchone()[0]
print(f"  有Elo数据的比赛: {filled}/{total}")

# 3. 查看2026赛季最新轮次Elo
print("\n【3. 2026赛季最新Elo排名】")
c.execute('''
    SELECT team_name, elo, round_number
    FROM team_elo_round
    WHERE league_code = 'KLEAGUE' AND season = '2026'
    AND round_number = (SELECT MAX(round_number) FROM team_elo_round WHERE league_code = 'KLEAGUE' AND season = '2026')
    ORDER BY elo DESC
    LIMIT 10
''')
print("  球队              Elo    轮次")
for r in c.fetchall():
    print(f"  {r[0]:<15} {r[1]:>6.0f}  第{r[2]}轮")

# 4. 验证某场比赛的Elo变化
print("\n【4. 2026赛季第1轮示例】")
c.execute('''
    SELECT home_team, away_team, home_score, away_score, 
           home_elo_before, away_elo_before, elo_change_home, elo_change_away
    FROM history_kleague
    WHERE season = '2026' AND round_number = 1
    LIMIT 3
''')
for r in c.fetchall():
    print(f"  {r[0]} vs {r[1]}: {r[2]}-{r[3]}")
    print(f"    Elo变化: {r[4]:.0f} → {r[4]+r[6]:.0f} (变化{r[6]:+.1f})")

conn.close()
