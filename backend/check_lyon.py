"""检查里昂比赛的详细数据"""
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 查找里昂的比赛
cursor.execute("""
    SELECT p.*, m.home_score, m.away_score, m.home_team, m.away_team
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    WHERE m.home_team LIKE '%里昂%' OR m.away_team LIKE '%里昂%'
""")
preds = cursor.fetchall()

print(f'Found {len(preds)} predictions for Lyon')

# 获取字段名
cursor.execute("PRAGMA table_info(predictions)")
cols = [col[1] for col in cursor.fetchall()]

for p in preds:
    print('\n=== Record ===')
    for i, col in enumerate(cols):
        print(f'  {col}: {p[i]}')

conn.close()
