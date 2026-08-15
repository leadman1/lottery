import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 查看2026赛季数据的round_number情况
print("2026赛季 round_number 分布:")
c.execute("""
    SELECT round_number, COUNT(*) as cnt 
    FROM history_kleague 
    WHERE season='2026'
    GROUP BY round_number
""")
for r in c.fetchall():
    print(f"  round_number={r[0]}: {r[1]}场比赛")

# 查看2026赛季数据样例
print("\n2026赛季数据样例:")
c.execute("""
    SELECT match_date, home_team, away_team, home_score, away_score, round_number
    FROM history_kleague 
    WHERE season='2026'
    ORDER BY match_date
    LIMIT 10
""")
for r in c.fetchall():
    print(f"  {r[0]}: {r[1]} vs {r[2]} ({r[3]}-{r[4]}), round={r[5]}")

# 对比2025赛季
print("\n2025赛季 round_number 分布:")
c.execute("""
    SELECT round_number, COUNT(*) as cnt 
    FROM history_kleague 
    WHERE season='2025'
    GROUP BY round_number
    ORDER BY round_number
""")
for r in c.fetchall():
    print(f"  round_number={r[0]}: {r[1]}场比赛")

conn.close()
