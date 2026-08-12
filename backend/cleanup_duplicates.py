"""
清理重复预测记录，只保留每场比赛的最新一条
"""
import sqlite3
conn = sqlite3.connect('e:\\AI编程\\彩票系统V1.0（qoder）\\backend\\football_prediction_v2.db')
cursor = conn.cursor()

print('=== 清理重复预测记录 ===')

# 统计清理前的数据
cursor.execute("SELECT COUNT(*) FROM predictions")
before_count = cursor.fetchone()[0]
print(f'清理前: {before_count}条')

# 找出每场比赛的最大ID（即最新预测）
cursor.execute("""
    SELECT match_id, MAX(id) as max_id
    FROM predictions
    GROUP BY match_id
""")
max_ids = {row[0]: row[1] for row in cursor.fetchall()}
print(f'比赛数: {len(max_ids)}场')

# 删除不是最大ID的重复记录
# 先找出要删除的ID
cursor.execute("""
    SELECT id FROM predictions p1
    WHERE EXISTS (
        SELECT 1 FROM predictions p2 
        WHERE p2.match_id = p1.match_id 
        AND p2.id > p1.id
    )
""")
ids_to_delete = [row[0] for row in cursor.fetchall()]
print(f'待删除的重复记录: {len(ids_to_delete)}条')

if ids_to_delete:
    # 批量删除
    placeholders = ','.join('?' * len(ids_to_delete))
    cursor.execute(f"DELETE FROM predictions WHERE id IN ({placeholders})", ids_to_delete)
    conn.commit()
    print(f'已删除: {cursor.rowcount}条')

# 统计清理后的数据
cursor.execute("SELECT COUNT(*) FROM predictions")
after_count = cursor.fetchone()[0]
print(f'\n清理后: {after_count}条')

# 验证
cursor.execute("""
    SELECT COUNT(DISTINCT match_id)
    FROM predictions
    WHERE is_correct IS NOT NULL
""")
valid_count = cursor.fetchone()[0]
print(f'有命中标记: {valid_count}条')

# 按置信度分类验证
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
    WHERE is_correct IS NOT NULL
    GROUP BY level
    ORDER BY level
""")
print('\n按置信度分类:')
for row in cursor.fetchall():
    rate = row[2]/row[1]*100 if row[1] > 0 else 0
    print(f'  {row[0]}: {row[1]}条, 命中{row[2]}条, 命中率{rate:.1f}%')

conn.close()

