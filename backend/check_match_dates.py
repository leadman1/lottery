"""
检查各日期比赛的状态
"""
import sqlite3
conn = sqlite3.connect('e:\\AI编程\\彩票系统V1.0（qoder）\\backend\\football_prediction_v2.db')
cursor = conn.cursor()

print('=== 各日期比赛状态 ===')

cursor.execute("""
    SELECT match_date, status, COUNT(*) as cnt
    FROM matches
    WHERE match_date >= '2026-08-01'
    GROUP BY match_date, status
    ORDER BY match_date DESC, status
""")
print('按日期和状态统计:')
for row in cursor.fetchall():
    print(f'  {row[0]} [{row[1]}]: {row[2]}场')

# 检查是否有未结束的预测
cursor.execute("""
    SELECT COUNT(*)
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    WHERE m.status != 'FINISHED' OR m.home_score IS NULL
""")
pending = cursor.fetchone()[0]
print(f'\n未结束的比赛: {pending}场')

# 检查8月1日-2日的比赛是否有预测
cursor.execute("""
    SELECT COUNT(*)
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    WHERE m.match_date <= '2026-08-02'
""")
early_preds = cursor.fetchone()[0]
print(f'8月1-2日的预测: {early_preds}条')

conn.close()
