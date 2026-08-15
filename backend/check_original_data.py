import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')
BACKUP_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_backup_20260801.db')

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print("=" * 70)
print("检查原始数据状态")
print("=" * 70)

# 1. 查看当前数据
print("\n【当前数据库】")
c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'history_%'")
tables = [r[0] for r in c.fetchall()]
print(f"历史表: {tables}")

# 2. 检查history_kleague表的elo字段原始数据
print("\n【history_kleague Elo数据】")
c.execute("SELECT COUNT(*) FROM history_kleague WHERE home_elo_before IS NOT NULL")
print(f"有Elo数据的比赛: {c.fetchone()[0]}")

# 查看一些有原始Elo数据的记录
print("\n【有原始Elo数据的记录样例】")
c.execute("""
    SELECT id, season, match_date, home_team, home_elo_before, away_elo_before
    FROM history_kleague 
    WHERE home_elo_before IS NOT NULL
    LIMIT 5
""")
for r in c.fetchall():
    print(f"  ID:{r[0]} 赛季:{r[1]} 日期:{r[2]} 主队:{r[3]} Elo:{r[4]}")

# 3. 检查备份库
print("\n【备份库】")
if os.path.exists(BACKUP_PATH):
    conn_bak = sqlite3.connect(BACKUP_PATH)
    c_bak = conn_bak.cursor()
    c_bak.execute("SELECT name FROM sqlite_master WHERE type='table'")
    bak_tables = [r[0] for r in c_bak.fetchall()]
    print(f"表列表: {bak_tables}")
    conn_bak.close()
else:
    print("备份库不存在")

conn.close()
