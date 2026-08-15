import sqlite3
import pandas as pd
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Excel文件路径
excel_path = r'c:/Users/Administrator/WorkBuddy/20260524112247/解放者杯_数据总表_2020-2026.xlsx'

# 数据库路径
db_path = r"e:\AI编程\彩票系统V1.0（qoder）\database\解放者杯\ucl.db"

# 读取Excel
print("Reading Excel file...")
df = pd.read_excel(excel_path)
print(f"Excel rows: {len(df)}")

# 连接数据库
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 获取数据库现有数据
cursor.execute("""
    SELECT season, stage, match_date, match_time, home_team, away_team, 
           score_full, score_home, score_away
    FROM matches
""")
existing = cursor.fetchall()
print(f"Database rows: {len(existing)}")

# 创建现有数据的键集合
existing_keys = set()
for row in existing:
    key = (str(row[0]), str(row[1]), str(row[2]), str(row[3]), str(row[4]), str(row[5]))
    existing_keys.add(key)

# 找出新增的数据
new_rows = []
duplicate_count = 0

for idx, row in df.iterrows():
    key = (
        str(row['赛季']),
        str(row['轮次']) if pd.notna(row['轮次']) else '',
        str(row['比赛日期']) if pd.notna(row['比赛日期']) else '',
        str(row['开赛时间']) if pd.notna(row['开赛时间']) else '',
        str(row['主队']) if pd.notna(row['主队']) else '',
        str(row['客队']) if pd.notna(row['客队']) else ''
    )
    
    if key not in existing_keys:
        new_rows.append(row)
    else:
        duplicate_count += 1

print(f"\nExisting records: {len(existing)}")
print(f"Duplicate records: {duplicate_count}")
print(f"New records to add: {len(new_rows)}")

# 按赛季分组显示
if new_rows:
    new_df = pd.DataFrame(new_rows)
    print("\nNew records by season:")
    for season in sorted(new_df['赛季'].unique()):
        count = len(new_df[new_df['赛季'] == season])
        print(f"  {season}: {count} matches")
    
    # 显示部分新增数据示例
    print("\nSample new records:")
    for i, r in enumerate(new_df.head(5).itertuples()):
        print(f"  {r._1} {r._2} {r._5} vs {r._6}")

conn.close()
