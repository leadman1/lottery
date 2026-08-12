import sqlite3

db_path = r'e:\AI编程\彩票系统V1.0（qoder）\database\挪超\nor.db'
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 获取所有球队
cursor.execute("""
    SELECT DISTINCT home_team FROM matches
    UNION
    SELECT DISTINCT away_team FROM matches
    ORDER BY home_team
""")

teams = [row[0] for row in cursor.fetchall()]
print(f"挪超球队总数: {len(teams)}")
print("\n球队列表:")
for t in teams:
    print(f'    "{t}": "",')
    
conn.close()
