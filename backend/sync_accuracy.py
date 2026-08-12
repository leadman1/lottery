"""
同步 is_correct 数据到 prediction_accuracy 表
从 predictions 表获取数据，预计算统计
"""
import sqlite3
from datetime import datetime

conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

print('=== 同步命中率统计数据 ===')

# 从 predictions 表统计
# 1. 总计统计
cursor.execute("""
    SELECT 
        COUNT(*) as total,
        SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) as correct
    FROM predictions
    WHERE is_correct IS NOT NULL
""")
total_stats = cursor.fetchone()
print(f'总计: {total_stats[0]}预测, {total_stats[1]}命中, {total_stats[1]/total_stats[0]*100:.1f}%')

# 2. 按置信度等级统计
print('\n--- 按置信度等级 ---')
cursor.execute("""
    SELECT 
        CASE 
            WHEN confidence >= 0.7 THEN 'A'
            WHEN confidence >= 0.5 THEN 'B'
            ELSE 'C'
        END as level,
        COUNT(*) as total,
        SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) as correct
    FROM predictions
    WHERE is_correct IS NOT NULL
    GROUP BY level
""")
level_stats = cursor.fetchall()
for row in level_stats:
    rate = row[2]/row[1]*100 if row[1] > 0 else 0
    print(f'  {row[0]}级: {row[1]}预测, {row[2]}命中, {rate:.1f}%')

# 3. 按EV门禁统计
print('\n--- 按EV门禁 ---')
cursor.execute("""
    SELECT 
        CASE WHEN ev_pass = 1 THEN 'EV通过' ELSE 'EV未通过' END as gate,
        COUNT(*) as total,
        SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) as correct
    FROM predictions
    WHERE is_correct IS NOT NULL
    GROUP BY ev_pass
""")
ev_stats = cursor.fetchall()
for row in ev_stats:
    rate = row[2]/row[1]*100 if row[1] > 0 else 0
    print(f'  {row[0]}: {row[1]}预测, {row[2]}命中, {rate:.1f}%')

# 4. 按EV范围统计
print('\n--- 按EV范围 ---')
ranges = [
    ('EV<0%', 'ev < 0'),
    ('0%<=EV<10%', 'ev >= 0 AND ev < 0.1'),
    ('10%<=EV<20%', 'ev >= 0.1 AND ev < 0.2'),
    ('20%<=EV<25%', 'ev >= 0.2 AND ev < 0.25'),
    ('EV>=25%', 'ev >= 0.25'),
]
for name, cond in ranges:
    cursor.execute(f"""
        SELECT COUNT(*), SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END)
        FROM predictions
        WHERE is_correct IS NOT NULL AND {cond}
    """)
    row = cursor.fetchone()
    if row[0] > 0:
        rate = row[1]/row[0]*100 if row[1] else 0
        print(f'  {name}: {row[0]}预测, {row[1] or 0}命中, {rate:.1f}%')

# 填充 prediction_accuracy 表
print('\n--- 填充 prediction_accuracy 表 ---')

# 清空表
cursor.execute('DELETE FROM prediction_accuracy')

# 插入总统计
rate = total_stats[1]/total_stats[0]*100 if total_stats[0] > 0 else 0
cursor.execute("""
    INSERT INTO prediction_accuracy 
    (model_version, date, total_predictions, correct_predictions, accuracy_rate, league)
    VALUES (?, ?, ?, ?, ?, ?)
""", ('v3.0', datetime.now().strftime('%Y-%m-%d'), total_stats[0], total_stats[1], rate/100, 'ALL'))

# 插入置信度等级统计
for row in level_stats:
    rate = row[2]/row[1]*100 if row[1] > 0 else 0
    cursor.execute("""
        INSERT INTO prediction_accuracy 
        (model_version, date, total_predictions, correct_predictions, accuracy_rate, league)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (f'v3.0_{row[0]}级', datetime.now().strftime('%Y-%m-%d'), row[1], row[2], rate/100, f'置信度{row[0]}'))

# 插入EV门禁统计
for row in ev_stats:
    rate = row[2]/row[1]*100 if row[1] > 0 else 0
    cursor.execute("""
        INSERT INTO prediction_accuracy 
        (model_version, date, total_predictions, correct_predictions, accuracy_rate, league)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (f'v3.0_{row[0]}', datetime.now().strftime('%Y-%m-%d'), row[1], row[2], rate/100, row[0]))

conn.commit()

# 验证
cursor.execute('SELECT COUNT(*) FROM prediction_accuracy')
print(f'\n验证: prediction_accuracy 表现在有 {cursor.fetchone()[0]} 条记录')

# 显示数据
print('\n=== prediction_accuracy 表数据 ===')
cursor.execute('SELECT * FROM prediction_accuracy')
for row in cursor.fetchall():
    print(f'  {row}')

conn.close()
print('\n完成!')
