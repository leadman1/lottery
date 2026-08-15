import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

print("=== ID=175 的比赛详情 ===")
cursor.execute("""
    SELECT m.id, m.period, m.match_num, m.league, m.home_score, m.away_score, 
           m.status, m.match_time, m.match_date,
           ht.name as home, at.name as away
    FROM matches m
    JOIN teams ht ON m.home_team_id = ht.id
    JOIN teams at ON m.away_team_id = at.id
    WHERE m.id = 175
""")

row = cursor.fetchone()
if row:
    print(f"ID: {row[0]}")
    print(f"期次(period): {row[1]}")
    print(f"编号(match_num): {row[2]}")
    print(f"联赛: {row[3]}")
    print(f"主队: {row[9]}")
    print(f"客队: {row[10]}")
    print(f"比分: {row[4]}-{row[5]}")
    print(f"状态: {row[6]}")
    print(f"比赛时间: {row[7]}")
    print(f"比赛日期: {row[8]}")

print("\n=== 检查是否存在期次为260811但主队含江原的比赛 ===")
cursor.execute("""
    SELECT id, period, match_num, match_date FROM matches 
    WHERE period = '260811' AND home_team_id IN (
        SELECT id FROM teams WHERE name LIKE '%江原%'
    )
""")
print(list(cursor.fetchall()))

conn.close()
