"""
检查预测记录数量
"""
import sqlite3
conn = sqlite3.connect('e:\\AI编程\\彩票系统V1.0（qoder）\\backend\\football_prediction_v2.db')
cursor = conn.cursor()

print('=== 检查预测记录 ===')

# 总预测数
cursor.execute("SELECT COUNT(*) FROM predictions")
total = cursor.fetchone()[0]
print(f'predictions表总记录: {total}')

# 有赛果的预测数
cursor.execute("""
    SELECT COUNT(*) 
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    WHERE m.status = 'FINISHED' AND m.home_score IS NOT NULL
""")
with_result = cursor.fetchone()[0]
print(f'有赛果的预测: {with_result}')

# 有is_correct的预测数
cursor.execute("SELECT COUNT(*) FROM predictions WHERE is_correct IS NOT NULL")
with_correct = cursor.fetchone()[0]
print(f'有命中标记的预测: {with_correct}')

# 预测来源分析 - 按日期
cursor.execute("""
    SELECT DATE(created_at), COUNT(*)
    FROM predictions
    GROUP BY DATE(created_at)
    ORDER BY DATE(created_at) DESC
    LIMIT 10
""")
print('\n按日期统计:')
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]}条')

# 检查是否有重复预测
cursor.execute("""
    SELECT match_id, COUNT(*) as cnt
    FROM predictions
    GROUP BY match_id
    HAVING cnt > 1
    ORDER BY cnt DESC
    LIMIT 10
""")
duplicates = cursor.fetchall()
print(f'\n重复预测的比赛数: {len(duplicates)}')
if duplicates:
    print('重复示例:')
    for row in duplicates[:5]:
        print(f'  match_id={row[0]}: {row[1]}条预测')

conn.close()
