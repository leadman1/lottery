"""检查各表的is_correct情况"""
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 检查 predictions 表
print('=== predictions 表 ===')
cursor.execute("SELECT COUNT(*) FROM predictions")
total = cursor.fetchone()[0]
print(f'总记录: {total}')

cursor.execute("SELECT COUNT(*) FROM predictions WHERE is_correct IS NOT NULL")
with_result = cursor.fetchone()[0]
print(f'有赛果(is_correct not null): {with_result}')

cursor.execute("SELECT COUNT(*) FROM predictions WHERE is_correct = 1")
correct = cursor.fetchone()[0]
print(f'命中(is_correct=1): {correct}')

cursor.execute("SELECT COUNT(*) FROM predictions WHERE is_correct = 0")
incorrect = cursor.fetchone()[0]
print(f'未中(is_correct=0): {incorrect}')

# 检查 prediction_analysis 表
print('\n=== prediction_analysis 表 ===')
cursor.execute("SELECT COUNT(*) FROM prediction_analysis")
total2 = cursor.fetchone()[0]
print(f'总记录: {total2}')

cursor.execute("SELECT COUNT(*) FROM prediction_analysis WHERE is_correct IS NOT NULL")
with_result2 = cursor.fetchone()[0]
print(f'有赛果(is_correct not null): {with_result2}')

# 显示几条预测记录
print('\n=== 预测记录示例 ===')
cursor.execute("""
    SELECT id, match_id, predicted_direction, confidence, is_correct, ev, ev_pass
    FROM predictions
    LIMIT 5
""")
for row in cursor.fetchall():
    print(f'  id={row[0]}, dir={row[2]}, conf={row[3]}, correct={row[4]}, ev={row[5]}, ev_pass={row[6]}')

conn.close()
