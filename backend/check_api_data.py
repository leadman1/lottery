"""
检查API返回的数据
"""
import sqlite3
conn = sqlite3.connect('e:\\AI编程\\彩票系统V1.0（qoder）\\backend\\football_prediction_v2.db')
cursor = conn.cursor()

print('=== 检查API数据来源 ===')

# API查询条件: is_correct IS NOT NULL AND confidence IS NOT NULL
cursor.execute("""
    SELECT COUNT(*)
    FROM predictions
    WHERE is_correct IS NOT NULL AND confidence IS NOT NULL
""")
api_count = cursor.fetchone()[0]
print(f'API返回的记录数: {api_count}')

# 去重后的比赛数
cursor.execute("""
    SELECT COUNT(DISTINCT match_id)
    FROM predictions
    WHERE is_correct IS NOT NULL AND confidence IS NOT NULL
""")
match_count = cursor.fetchone()[0]
print(f'去重后的比赛数: {match_count}')

# 按置信度分类
print('\n按置信度分类:')
cursor.execute("""
    SELECT 
        CASE 
            WHEN confidence >= 0.7 THEN 'A级(>=70%)'
            WHEN confidence >= 0.5 THEN 'B级(50-70%)'
            ELSE 'C级(<50%)'
        END as level,
        COUNT(*) as total,
        SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) as correct
    FROM predictions
    WHERE is_correct IS NOT NULL AND confidence IS NOT NULL
    GROUP BY level
    ORDER BY level
""")
for row in cursor.fetchall():
    rate = row[2]/row[1]*100 if row[1] > 0 else 0
    print(f'  {row[0]}: {row[1]}条, 命中{row[2]}条, 命中率{rate:.1f}%')

conn.close()
