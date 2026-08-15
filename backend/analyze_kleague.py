import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print("=" * 70)
print("K联赛数据结构分析")
print("=" * 70)

# 1. 检查K联赛历史表
print("\n【1. 历史比赛表结构】")
c.execute("PRAGMA table_info(history_kleague)")
cols = c.fetchall()
for col in cols:
    print(f"  {col[1]}: {col[2]}")

# 2. 统计数据
print("\n【2. K联赛数据统计】")
c.execute("SELECT COUNT(*) FROM history_kleague")
total = c.fetchone()[0]
print(f"  总比赛数: {total}")

c.execute("SELECT DISTINCT season FROM history_kleague ORDER BY season")
seasons = [r[0] for r in c.fetchall()]
print(f"  赛季: {seasons}")

# 3. 检查Elo相关表
print("\n【3. ELO相关表】")
c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%elo%'")
elo_tables = [r[0] for r in c.fetchall()]
print(f"  ELO表: {elo_tables}")

for table in elo_tables:
    c.execute(f"SELECT COUNT(*) FROM {table} WHERE league_code LIKE '%K%'")
    count = c.fetchone()[0]
    print(f"    {table}: {count} 条K联赛记录")

# 4. 检查 team_elo_round 表结构
print("\n【4. team_elo_round 表结构】")
c.execute("PRAGMA table_info(team_elo_round)")
cols = c.fetchall()
for col in cols:
    print(f"  {col[1]}: {col[2]}")

# 5. 查看当前K联赛最新Elo数据
print("\n【5. K联赛当前Elo (最新轮次)】")
c.execute('''
    SELECT e.season, e.round_number, e.team_name, e.elo
    FROM team_elo_round e
    WHERE e.league_code = 'KLEAGUE'
    AND e.round_number = (
        SELECT MAX(round_number) FROM team_elo_round WHERE league_code = 'KLEAGUE' AND season = e.season
    )
    AND e.season = (SELECT MAX(season) FROM team_elo_round WHERE league_code = 'KLEAGUE')
    ORDER BY e.elo DESC
    LIMIT 10
''')
rows = c.fetchall()
if rows:
    print(f"  赛季: {rows[0][0]}, 轮次: {rows[0][1]}")
    for r in rows:
        print(f"    {r[2]}: {r[3]:.1f}")
else:
    print("  暂无数据")

conn.close()
