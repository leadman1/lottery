import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

print("=== 检查江原FC vs 大阪钢巴 ===")
cursor.execute("""
    SELECT m.id, m.period, m.league, m.home_score, m.away_score, m.status,
           ht.name as home, at.name as away, m.match_time
    FROM matches m
    JOIN teams ht ON m.home_team_id = ht.id
    JOIN teams at ON m.away_team_id = at.id
    WHERE ht.name LIKE '%江原%' OR at.name LIKE '%大阪%'
""")

for row in cursor.fetchall():
    print(f"ID: {row[0]}, 期次: {row[1]}, {row[6]} vs {row[7]}, "
          f"比分: {row[3]}-{row[4]}, 状态: {row[5]}, 时间: {row[8]}")

print("\n=== 260811期所有比赛 ===")
cursor.execute("""
    SELECT m.id, m.period, ht.name as home, at.name as away, 
           m.home_score, m.away_score, m.status
    FROM matches m
    JOIN teams ht ON m.home_team_id = ht.id
    JOIN teams at ON m.away_team_id = at.id
    WHERE m.period = '260811'
    ORDER BY m.match_time
""")

for row in cursor.fetchall():
    print(f"ID: {row[0]}, {row[2]} vs {row[3]}, 比分: {row[4]}-{row[5]}, 状态: {row[6]}")

conn.close()
