"""
重建team_elo_round表，使用新结构
"""
import sqlite3

db_path = 'football_prediction_v2.db'
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 1. 删除旧表
print("删除旧表...")
cursor.execute("DROP TABLE IF EXISTS team_elo_round")

# 2. 创建新表
print("创建新表...")
cursor.execute("""
CREATE TABLE team_elo_round (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    team_name VARCHAR(100) NOT NULL,
    league_code VARCHAR(20) NOT NULL,
    season VARCHAR(20) NOT NULL,
    round_number INTEGER NOT NULL,
    round_name VARCHAR(50),
    match_date DATETIME,
    elo FLOAT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
)
""")

# 3. 创建索引
print("创建索引...")
cursor.execute("CREATE INDEX idx_elo_round_team ON team_elo_round(league_code, season, team_name)")
cursor.execute("CREATE INDEX idx_elo_round_round ON team_elo_round(league_code, season, round_number)")

conn.commit()

# 验证
cursor.execute("PRAGMA table_info(team_elo_round)")
columns = cursor.fetchall()
print("\n=== 新表结构 ===")
for col in columns:
    print(f"  {col[1]}: {col[2]}")

conn.close()
print("\n表重建完成!")
