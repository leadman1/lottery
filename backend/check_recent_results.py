"""
检查/recent API实际返回的数据
"""
import sqlite3
conn = sqlite3.connect('e:\\AI编程\\彩票系统V1.0（qoder）\\backend\\football_prediction_v2.db')
cursor = conn.cursor()

print('=== /recent API查询结果 ===')

# /recent API的查询条件
cursor.execute("""
    SELECT COUNT(*) as total
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    WHERE m.status = 'FINISHED' AND m.home_score IS NOT NULL
""")
total = cursor.fetchone()[0]
print(f'总记录: {total}')

# 按比赛日期分组
cursor.execute("""
    SELECT m.match_date, COUNT(*) as cnt
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    WHERE m.status = 'FINISHED' AND m.home_score IS NOT NULL
    GROUP BY m.match_date
    ORDER BY m.match_date DESC
""")
print('\n按比赛日期:')
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]}条')

# 检查8月1-2日的记录
cursor.execute("""
    SELECT p.id, m.match_date, ht.name, at.name, m.home_score, m.away_score
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    JOIN teams ht ON m.home_team_id = ht.id
    JOIN teams at ON m.away_team_id = at.id
    WHERE m.match_date <= '2026-08-02'
      AND m.status = 'FINISHED' 
      AND m.home_score IS NOT NULL
    ORDER BY m.match_date DESC
""")
early_records = cursor.fetchall()
print(f'\n8月1-2日的预测记录: {len(early_records)}条')
for row in early_records[:5]:
    print(f'  ID={row[0]} {row[1]} {row[2][:6]} vs {row[3][:6]} {row[4]}-{row[5]}')

conn.close()
