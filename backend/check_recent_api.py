"""
检查API实际返回的记录数
"""
import sqlite3
conn = sqlite3.connect('e:\\AI编程\\彩票系统V1.0（qoder）\\backend\\football_prediction_v2.db')
cursor = conn.cursor()

print('=== 检查API实际返回 ===')

# 检查/recent API的查询结果
cursor.execute("""
    SELECT COUNT(*)
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    WHERE m.status = 'FINISHED' AND m.home_score IS NOT NULL
""")
api_result = cursor.fetchone()[0]
print(f'/recent API应返回: {api_result}条')

# 检查表格分页显示
# 前端 pagination={{ pageSize: 15 }}
print(f'前端分页: 每页15条')

# 计算总页数
pages = (api_result + 14) // 15
print(f'总页数: {pages}')

# 检查为什么是54
# 可能是54 = 3页 + 9条?
cursor.execute("""
    SELECT id, match_id, home_team, away_team
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    JOIN teams ht ON m.home_team_id = ht.id
    JOIN teams at ON m.away_team_id = at.id
    WHERE m.status = 'FINISHED' AND m.home_score IS NOT NULL
    ORDER BY m.match_time DESC
    LIMIT 60
""")
all_records = cursor.fetchall()
print(f'\n前60条比赛:')
for i, row in enumerate(all_records[:10]):
    print(f'  {i+1}. ID={row[0]} {row[2][:8]} vs {row[3][:8]}')
print(f'  ...')
print(f'  共{len(all_records)}条')

conn.close()
