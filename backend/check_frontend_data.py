"""
检查前台实际显示的数据来源
"""
import sqlite3
conn = sqlite3.connect('e:\\AI编程\\彩票系统V1.0（qoder）\\backend\\football_prediction_v2.db')
cursor = conn.cursor()

print('=== 检查前台数据来源 ===')

# 检查matches表中已结束的比赛数
cursor.execute("""
    SELECT COUNT(*) 
    FROM matches 
    WHERE status = 'FINISHED' AND home_score IS NOT NULL
""")
finished_matches = cursor.fetchone()[0]
print(f'matches表中已结束比赛: {finished_matches}场')

# 检查与预测关联的比赛中已结束的
cursor.execute("""
    SELECT COUNT(DISTINCT p.match_id)
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    WHERE m.status = 'FINISHED' AND m.home_score IS NOT NULL
""")
linked_matches = cursor.fetchone()[0]
print(f'有关联预测的已结束比赛: {linked_matches}场')

# 检查有is_correct的预测数
cursor.execute("""
    SELECT COUNT(*)
    FROM predictions
    WHERE is_correct IS NOT NULL
""")
has_correct = cursor.fetchone()[0]
print(f'有命中标记的预测: {has_correct}条')

# 检查prediction_analysis表的记录数
cursor.execute("SELECT COUNT(*) FROM prediction_analysis")
analysis_count = cursor.fetchone()[0]
print(f'\nprediction_analysis表: {analysis_count}条')

# 检查prediction_accuracy表的记录数
cursor.execute("SELECT COUNT(*) FROM prediction_accuracy")
accuracy_count = cursor.fetchone()[0]
print(f'prediction_accuracy表: {accuracy_count}条')

# 检查可能的54条来源
# 可能是只计算了K联赛或其他特定联赛
cursor.execute("""
    SELECT league, COUNT(*) as cnt
    FROM matches
    WHERE status = 'FINISHED' AND home_score IS NOT NULL
    GROUP BY league
""")
print('\n按联赛统计已结束比赛:')
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]}场')

conn.close()
