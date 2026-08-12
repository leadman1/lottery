"""检查统计相关表结构"""
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 检查 prediction_accuracy 表
print('=== prediction_accuracy 表 ===')
cursor.execute("PRAGMA table_info(prediction_accuracy)")
for col in cursor.fetchall():
    print(f'  {col[1]}: {col[2]}')

# 检查 prediction_analysis 表
print('\n=== prediction_analysis 表 ===')
cursor.execute("PRAGMA table_info(prediction_analysis)")
for col in cursor.fetchall():
    print(f'  {col[1]}: {col[2]}')

# 检查 predictions 表的命中相关字段
print('\n=== predictions 表命中相关字段 ===')
cursor.execute("PRAGMA table_info(predictions)")
for col in cursor.fetchall():
    if col[1] in ['id', 'match_id', 'predicted_direction', 'is_correct', 'ev', 'ev_pass', 'confidence', 'recommendation']:
        print(f'  {col[1]}: {col[2]}')

conn.close()
