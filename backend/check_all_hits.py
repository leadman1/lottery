"""
详细检查每条预测的命中情况
"""
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('e:\\AI编程\\彩票系统V1.0（qoder）\\backend\\football_prediction_v2.db')
cursor = conn.cursor()

print('=== 检查预测命中情况 ===')

# 获取所有预测及其比赛结果
cursor.execute("""
    SELECT 
        p.id as pred_id,
        p.predicted_direction,
        p.is_correct as current_is_correct,
        m.home_score,
        m.away_score,
        m.status,
        ht.name as home_team,
        at.name as away_team
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    JOIN teams ht ON m.home_team_id = ht.id
    JOIN teams at ON m.away_team_id = at.id
    WHERE m.status = 'FINISHED' AND m.home_score IS NOT NULL
    ORDER BY p.id
    LIMIT 20
""")

predictions = cursor.fetchall()

print('ID    预测方向    当前命中    比分       实际结果    球队')
print('-' * 80)

for row in predictions:
    pred_id, pred_dir, current_correct, home_score, away_score, status, home_team, away_team = row
    
    # 计算实际结果
    if home_score > away_score:
        actual_result = 'home'
    elif home_score < away_score:
        actual_result = 'away'
    else:
        actual_result = 'draw'
    
    # 判断是否命中
    is_correct = pred_dir == actual_result
    
    # 标记
    mark = 'V' if current_correct == 1 else 'X'
    correct_mark = '正确' if current_correct == 1 else ('错误' if current_correct == 0 else '待定')
    
    print(f'{pred_id:<6} {pred_dir:<10} {mark}{correct_mark:<6} {home_score}-{away_score}    {actual_result:<8} {home_team[:8]} vs {away_team[:8]}')

# 统计
cursor.execute("""
    SELECT 
        COUNT(*) as total,
        SUM(CASE WHEN p.is_correct = 1 THEN 1 ELSE 0 END) as correct,
        SUM(CASE WHEN p.is_correct = 0 THEN 1 ELSE 0 END) as incorrect,
        SUM(CASE WHEN p.is_correct IS NULL THEN 1 ELSE 0 END) as pending
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    WHERE m.status = 'FINISHED' AND m.home_score IS NOT NULL
""")
stats = cursor.fetchone()

print(f'\n=== 统计 ===')
print(f'总数: {stats[0]}')
print(f'命中: {stats[1]} ({stats[1]/stats[0]*100:.1f}%)' if stats[0] > 0 else '命中: 0')
print(f'未中: {stats[2]}')
print(f'待定: {stats[3]}')

conn.close()
