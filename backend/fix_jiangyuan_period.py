import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

print("=== 修复江原FC vs 大阪钢巴 (ID=175) 的期次 ===")

# 先查看当前状态
cursor.execute("""
    SELECT m.id, m.period, ht.name, at.name
    FROM matches m
    JOIN teams ht ON m.home_team_id = ht.id
    JOIN teams at ON m.away_team_id = at.id
    WHERE m.id = 175
""")
row = cursor.fetchone()
print(f"修复前: ID={row[0]}, 期次={row[1]}, {row[2]} vs {row[3]}")

# 更新期次
cursor.execute("UPDATE matches SET period = '260811' WHERE id = 175")
conn.commit()

# 验证
cursor.execute("""
    SELECT m.id, m.period, ht.name, at.name
    FROM matches m
    JOIN teams ht ON m.home_team_id = ht.id
    JOIN teams at ON m.away_team_id = at.id
    WHERE m.id = 175
""")
row = cursor.fetchone()
print(f"修复后: ID={row[0]}, 期次={row[1]}, {row[2]} vs {row[3]}")

print("\n修复成功!")

conn.close()
