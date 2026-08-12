"""
检查预测记录的时间分布
"""
import sqlite3
conn = sqlite3.connect('e:\\AI编程\\彩票系统V1.0（qoder）\\backend\\football_prediction_v2.db')
cursor = conn.cursor()

print('=== 预测记录时间分布 ===')

# 按日期统计预测记录
cursor.execute("""
    SELECT DATE(created_at) as date, COUNT(*) as cnt
    FROM predictions
    GROUP BY DATE(created_at)
    ORDER BY date DESC
""")
print('按预测创建日期:')
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]}条')

# 按比赛日期统计
cursor.execute("""
    SELECT DATE(match_time) as date, COUNT(*) as cnt
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    GROUP BY DATE(match_time)
    ORDER BY date DESC
    LIMIT 20
""")
print('\n按比赛日期:')
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]}条')

# 检查最早和最新的预测
cursor.execute("""
    SELECT MIN(created_at), MAX(created_at)
    FROM predictions
""")
dates = cursor.fetchone()
print(f'\n预测时间范围: {dates[0]} ~ {dates[1]}')

# 检查matches表中最早有赛果的比赛
cursor.execute("""
    SELECT MIN(match_date), MAX(match_date)
    FROM matches
    WHERE status = 'FINISHED' AND home_score IS NOT NULL
""")
match_dates = cursor.fetchone()
print(f'比赛时间范围: {match_dates[0]} ~ {match_dates[1]}')

conn.close()
