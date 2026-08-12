"""
批量更新所有预测的命中情况
"""
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('e:\\AI编程\\彩票系统V1.0（qoder）\\backend\\football_prediction_v2.db')
cursor = conn.cursor()

print('=== 批量更新命中情况 ===')

# 获取所有有赛果的预测
cursor.execute("""
    SELECT 
        p.id as pred_id,
        p.predicted_direction,
        m.home_score,
        m.away_score
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    WHERE m.status = 'FINISHED' 
      AND m.home_score IS NOT NULL 
      AND m.away_score IS NOT NULL
""")

predictions = cursor.fetchall()

updated = 0
for row in predictions:
    pred_id, pred_dir, home_score, away_score = row
    
    # 计算实际结果
    if home_score > away_score:
        actual_result = 'home'
    elif home_score < away_score:
        actual_result = 'away'
    else:
        actual_result = 'draw'
    
    # 判断是否命中
    is_correct = 1 if pred_dir == actual_result else 0
    
    # 更新数据库
    cursor.execute("""
        UPDATE predictions 
        SET is_correct = ?
        WHERE id = ?
    """, (is_correct, pred_id))
    
    updated += 1

conn.commit()
print(f'已更新: {updated}条')

# 验证
cursor.execute("""
    SELECT 
        COUNT(*) as total,
        SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) as correct
    FROM predictions
    WHERE is_correct IS NOT NULL
""")
stats = cursor.fetchone()
print(f'\n=== 更新后统计 ===')
print(f'总数: {stats[0]}')
print(f'命中: {stats[1]}')
print(f'命中率: {stats[1]/stats[0]*100:.1f}%' if stats[0] > 0 else '无数据')

conn.close()
