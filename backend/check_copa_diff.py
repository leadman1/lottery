import sqlite3
import pandas as pd
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 文件路径
excel_path = r'c:/Users/Administrator/WorkBuddy/20260524112247/解放者杯_数据总表_2020-2026.xlsx'
db_path = r"e:\AI编程\彩票系统V1.0（qoder）\database\解放者杯\ucl.db"

# 读取Excel
df = pd.read_excel(excel_path)
print(f"Excel rows: {len(df)}")

# 连接数据库
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 获取数据库现有数据，按主键排序
cursor.execute("""
    SELECT match_id, season, stage, match_date, match_time, home_team, away_team, 
           score_full, score_home, score_away
    FROM matches
    ORDER BY match_id
""")
existing = {row[0]: row for row in cursor.fetchall()}
print(f"Database rows: {len(existing)}")

# 检查差异
score_changes = []
for idx, row in df.iterrows():
    match_id = idx + 1
    if match_id in existing:
        db_row = existing[match_id]
        excel_score = str(row['全场比分']) if pd.notna(row['全场比分']) else None
        db_score = db_row[7]  # score_full
        
        # 比较比分
        if excel_score != db_score:
            score_changes.append({
                'match_id': match_id,
                'home': row['主队'],
                'away': row['客队'],
                'db_score': db_score,
                'excel_score': excel_score
            })

print(f"\nScore differences found: {len(score_changes)}")
if score_changes:
    print("\nDifferences:")
    for change in score_changes[:10]:
        print(f"  ID={change['match_id']}: {change['home']} vs {change['away']}")
        print(f"    DB: {change['db_score']} -> Excel: {change['excel_score']}")

conn.close()
