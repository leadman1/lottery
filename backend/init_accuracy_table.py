"""
初始化 prediction_accuracy 表
根据 prediction_analysis 表的数据，预计算命中率统计
"""
import sys
sys.path.insert(0, '.')

import sqlite3
from datetime import datetime

conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

print('=== 填充 prediction_accuracy 表 ===')

# 方案1：按日期统计
print('\n--- 按日期统计 ---')
cursor.execute("""
    SELECT 
        DATE(created_at) as date,
        COUNT(*) as total,
        SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) as correct
    FROM prediction_analysis
    WHERE is_correct IS NOT NULL
    GROUP BY DATE(created_at)
    ORDER BY date DESC
""")
date_stats = cursor.fetchall()

print(f'按日期统计: {len(date_stats)} 条')
for row in date_stats[:5]:
    print(f'  {row[0]}: {row[1]}预测, {row[2]}命中')

# 方案2：按联赛统计
print('\n--- 按联赛统计 ---')
cursor.execute("""
    SELECT 
        league_code,
        COUNT(*) as total,
        SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) as correct
    FROM prediction_analysis
    WHERE is_correct IS NOT NULL
    GROUP BY league_code
""")
league_stats = cursor.fetchall()

print(f'按联赛统计: {len(league_stats)} 条')
for row in league_stats:
    rate = row[2]/row[1]*100 if row[1] > 0 else 0
    print(f'  {row[0]}: {row[1]}预测, {row[2]}命中, {rate:.1f}%')

# 方案3：按置信度等级统计
print('\n--- 按置信度等级统计 ---')
cursor.execute("""
    SELECT 
        CASE 
            WHEN confidence >= 0.7 THEN 'A'
            WHEN confidence >= 0.5 THEN 'B'
            ELSE 'C'
        END as level,
        COUNT(*) as total,
        SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) as correct
    FROM prediction_analysis
    WHERE is_correct IS NOT NULL
    GROUP BY level
""")
level_stats = cursor.fetchall()

print(f'按置信度等级统计: {len(level_stats)} 条')
for row in level_stats:
    rate = row[2]/row[1]*100 if row[1] > 0 else 0
    print(f'  {row[0]}级: {row[1]}预测, {row[2]}命中, {rate:.1f}%')

# 填充 prediction_accuracy 表
print('\n--- 填充 prediction_accuracy 表 ---')

# 先清空表
cursor.execute('DELETE FROM prediction_accuracy')

# 按日期插入
for row in date_stats:
    date_str = row[0]
    total = row[1]
    correct = row[2] or 0
    rate = correct / total if total > 0 else 0
    
    cursor.execute("""
        INSERT INTO prediction_accuracy 
        (model_version, date, total_predictions, correct_predictions, accuracy_rate, league)
        VALUES (?, ?, ?, ?, ?, ?)
    """, ('v3.0', date_str, total, correct, rate, 'ALL'))

# 按联赛插入
for row in league_stats:
    league = row[0]
    total = row[1]
    correct = row[2] or 0
    rate = correct / total if total > 0 else 0
    
    cursor.execute("""
        INSERT INTO prediction_accuracy 
        (model_version, date, total_predictions, correct_predictions, accuracy_rate, league)
        VALUES (?, ?, ?, ?, ?, ?)
    """, ('v3.0', datetime.now().strftime('%Y-%m-%d'), total, correct, rate, league))

conn.commit()

# 验证
cursor.execute('SELECT COUNT(*) FROM prediction_accuracy')
print(f'\n验证: prediction_accuracy 表现在有 {cursor.fetchone()[0]} 条记录')

conn.close()
print('\n完成!')
