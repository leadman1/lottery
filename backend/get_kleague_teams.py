"""
获取K联赛历史数据库中所有球队名称
"""
import sqlite3
import os

db_path = 'e:/AI编程/彩票系统V1.0（qoder）/database/K联赛/kleague.db'
conn = sqlite3.connect(db_path)
conn.text_factory = str
cursor = conn.cursor()

# 获取所有球队名称
cursor.execute('SELECT DISTINCT home_team FROM matches UNION SELECT DISTINCT away_team FROM matches ORDER BY home_team')
teams = cursor.fetchall()

print("=== K联赛历史球队名称 ===")
print()
for t in teams:
    print(f'"{t[0]}",')

print()
print(f"共 {len(teams)} 支球队")

conn.close()
