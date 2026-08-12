"""
重新检查并更新所有预测的命中情况
"""
import sqlite3
conn = sqlite3.connect('e:\\AI编程\\彩票系统V1.0（qoder）\\backend\\football_prediction_v2.db')
cursor = conn.cursor()

print('=== 重新检查命中情况 ===')

# 获取所有预测及其对应的比赛结果
cursor.execute("""
    SELECT 
        p.id as pred_id,
        p.match_id,
        p.predicted_direction,
        p.home_win_prob,
        p.draw_prob,
        p.away_win_prob,
        m.home_score,
        m.away_score,
        m.status,
        ht.name as home_team,
        at.name as away_team
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    JOIN teams ht ON m.home_team_id = ht.id
    JOIN teams at ON m.away_team_id = at.id
    ORDER BY p.id
""")

predictions = cursor.fetchall()

updated = 0
no_result = 0

for row in predictions:
    pred_id, match_id, pred_dir, home_prob, draw_prob, away_prob, home_score, away_score, status, home_team, away_team = row
    
    # 只处理已结束的比赛
    if status != 'finished' or home_score is None or away_score is None:
        no_result += 1
        continue
    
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
        SET is_correct = ?, 
            actual_result = ?,
            home_score = ?,
            away_score = ?
        WHERE id = ?
    """, (is_correct, actual_result, home_score, away_score, pred_id))
    
    updated += 1

conn.commit()
print(f'已更新: {updated}条')
print(f'无赛果: {no_result}条')

# 统计命中率
cursor.execute("""
    SELECT 
        COUNT(*) as total,
        SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) as correct
    FROM predictions
    WHERE is_correct IS NOT NULL
""")
stats = cursor.fetchone()
print(f'\n=== 统计 ===')
print(f'总预测: {stats[0]}条')
print(f'命中: {stats[1]}条')
print(f'命中率: {stats[1]/stats[0]*100:.1f}%' if stats[0] > 0 else '无数据')

conn.close()
