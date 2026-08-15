# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== 清理2020年team_season_stats重复数据 ===')

# 检查有多少重复记录
c.execute('''
    SELECT team_name, COUNT(*) as cnt 
    FROM team_season_stats 
    WHERE league_code="K1" AND season="2020"
    GROUP BY team_name
    HAVING cnt > 1
''')
duplicates = c.fetchall()
print(f'有重复的球队: {len(duplicates)}')

# 删除重复记录，只保留最新的（round_number最大的）
print('\n删除重复记录...')
c.execute('''
    DELETE FROM team_season_stats 
    WHERE league_code="K1" AND season="2020" 
    AND id NOT IN (
        SELECT MAX(id) 
        FROM team_season_stats 
        WHERE league_code="K1" AND season="2020"
        GROUP BY team_name
    )
''')
conn.commit()
print(f'删除了 {c.rowcount} 条重复记录')

# 验证
c.execute('''
    SELECT team_name, points, played
    FROM team_season_stats 
    WHERE league_code="K1" AND season="2020"
    ORDER BY points DESC
''')
print('\n清理后的2020年积分榜:')
for row in c.fetchall():
    print(f'  {row[0]}: {row[1]}分 {row[2]}场')

conn.close()
