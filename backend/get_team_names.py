"""
获取K联赛球队名称中文映射
从历史数据库中提取 teams 表的 name_cn 和 name_en
"""
import sqlite3
import os

db_dir = os.path.join(os.path.dirname(__file__), '..', 'database', 'K联赛')
kleague_db = os.path.join(db_dir, 'kleague.db')

conn = sqlite3.connect(kleague_db)
conn.text_factory = str
cursor = conn.cursor()

# 获取所有球队的中英文名称
cursor.execute('SELECT name_cn, name_en FROM teams ORDER BY name_cn')
teams = cursor.fetchall()

print("=== 球队中文名称映射 ===")
print()
print("# 英文名 -> 中文名")
print("TEAM_NAME_MAP = {")
for cn, en in teams:
    if cn and en:
        print(f'    "{en}": "{cn}",')
print("}")
print()
print(f"共 {len([t for t in teams if t[0] and t[1]])} 支球队")

conn.close()
