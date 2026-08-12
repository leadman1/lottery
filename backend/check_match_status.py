"""
检查比赛状态和赛果
"""
import sqlite3
conn = sqlite3.connect('e:\\AI编程\\彩票系统V1.0（qoder）\\backend\\football_prediction_v2.db')
cursor = conn.cursor()

print('=== 检查比赛状态 ===')

# 检查matches表的状态分布
cursor.execute("""
    SELECT status, COUNT(*) 
    FROM matches 
    GROUP BY status
""")
print('Matches表状态:')
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]}条')

# 检查有赛果的比赛
cursor.execute("""
    SELECT COUNT(*) 
    FROM matches 
    WHERE home_score IS NOT NULL AND away_score IS NOT NULL
""")
print(f'\n有比分记录: {cursor.fetchone()[0]}条')

# 检查prediction对应的比赛
cursor.execute("""
    SELECT DISTINCT m.status, COUNT(*) 
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    GROUP BY m.status
""")
print('\n预测对应的比赛状态:')
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]}条')

# 显示几条示例
cursor.execute("""
    SELECT m.id, m.status, m.home_score, m.away_score, ht.name, at.name
    FROM matches m
    JOIN teams ht ON m.home_team_id = ht.id
    JOIN teams at ON m.away_team_id = at.id
    LIMIT 10
""")
print('\n前10场比赛示例:')
for row in cursor.fetchall():
    print(f'  ID={row[0]} status={row[1]} score={row[2]}-{row[3]} {row[4]} vs {row[5]}')

conn.close()
