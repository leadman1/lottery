import sqlite3
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

db_path = r"e:\AI编程\彩票系统V1.0（qoder）\database\解放者杯\ucl.db"

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 检查表结构
print("=== Table Structure ===")
cursor.execute("PRAGMA table_info(matches)")
for col in cursor.fetchall():
    print(f"  {col[1]} ({col[2]})")

# 检查欧赔和亚盘数据
print("\n=== European Odds Sample ===")
cursor.execute("""
    SELECT home_team, away_team, eu_start_home, eu_start_draw, eu_start_away,
           eu_end_home, eu_end_draw, eu_end_away
    FROM matches 
    WHERE eu_start_home IS NOT NULL 
    LIMIT 5
""")
for row in cursor.fetchall():
    print(f"  {row[0]} vs {row[1]}: {row[2]}-{row[3]}-{row[4]} / {row[5]}-{row[6]}-{row[7]}")

# 检查亚盘数据
print("\n=== Asian Handicap Sample ===")
cursor.execute("""
    SELECT home_team, away_team, au_start_handicap, au_start_home_odds, au_start_away_odds
    FROM matches 
    WHERE au_start_handicap IS NOT NULL 
    LIMIT 5
""")
for row in cursor.fetchall():
    print(f"  {row[0]} vs {row[1]}: {row[2]} @ {row[3]}/{row[4]}")

# 统计有欧赔和亚盘数据的比赛数
print("\n=== Data Statistics ===")
cursor.execute("SELECT COUNT(*) FROM matches WHERE eu_start_home IS NOT NULL")
eu_count = cursor.fetchone()[0]
print(f"Matches with EU odds: {eu_count}")

cursor.execute("SELECT COUNT(*) FROM matches WHERE au_start_handicap IS NOT NULL")
ah_count = cursor.fetchone()[0]
print(f"Matches with Asian handicap: {ah_count}")

cursor.execute("SELECT COUNT(*) FROM matches")
total = cursor.fetchone()[0]
print(f"Total matches: {total}")

conn.close()
