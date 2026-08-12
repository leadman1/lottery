"""
检查predictions和matches的关联
"""
import sqlite3
conn = sqlite3.connect('e:\\AI编程\\彩票系统V1.0（qoder）\\backend\\football_prediction_v2.db')
cursor = conn.cursor()

print('=== 检查predictions和matches关联 ===')

# 检查predictions表中的match_id范围
cursor.execute("""
    SELECT MIN(match_id), MAX(match_id), COUNT(DISTINCT match_id)
    FROM predictions
""")
result = cursor.fetchone()
print(f'Predictions中match_id: 最小={result[0]}, 最大={result[1]}, 去重数={result[2]}')

# 检查matches表中的id范围
cursor.execute("""
    SELECT MIN(id), MAX(id), COUNT(*)
    FROM matches
    WHERE status = 'FINISHED'
""")
result = cursor.fetchone()
print(f'Matches中FINISHED: 最小={result[0]}, 最大={result[1]}, 总数={result[2]}')

# 检查是否有关联的预测
cursor.execute("""
    SELECT COUNT(DISTINCT p.match_id)
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    WHERE m.status = 'FINISHED' AND m.home_score IS NOT NULL
""")
linked = cursor.fetchone()[0]
print(f'\n有关联赛果的预测: {linked}条')

# 尝试匹配
cursor.execute("""
    SELECT p.id, p.match_id, m.home_score, m.away_score, m.status
    FROM predictions p
    LEFT JOIN matches m ON p.match_id = m.id
    LIMIT 5
""")
print('\n预测与比赛关联示例:')
for row in cursor.fetchall():
    print(f'  pred_id={row[0]} match_id={row[1]} score={row[2]}-{row[3]} status={row[4]}')

conn.close()
