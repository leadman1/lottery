import sqlite3
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

db_path = r"e:\AI编程\彩票系统V1.0（qoder）\backend\football_prediction.db"

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("=== Predictions Table Full Analysis ===")
cursor.execute("SELECT COUNT(*) FROM predictions")
print(f"Total predictions: {cursor.fetchone()[0]}")

cursor.execute("""
    SELECT match_id, COUNT(*) as cnt 
    FROM predictions 
    GROUP BY match_id 
    ORDER BY cnt DESC
""")
rows = cursor.fetchall()
print(f"\nUnique matches with predictions: {len(rows)}")

# 显示前10个
print("\nTop 10 matches by prediction count:")
for row in rows[:10]:
    print(f"  Match {row[0]}: {row[1]} predictions")

# 统计分布
print("\nPrediction count distribution:")
for row in rows:
    print(f"  Match {row[0]}: {row[1]} predictions")

# 按is_correct统计
print("\n=== Accuracy Stats ===")
cursor.execute("""
    SELECT 
        CASE WHEN is_correct = 1 THEN 'Correct' ELSE 'Incorrect' END as result,
        COUNT(*) as cnt
    FROM predictions
    WHERE is_correct IS NOT NULL
    GROUP BY result
""")
for row in cursor.fetchall():
    print(f"  {row[0]}: {row[1]}")

# 按confidence统计
print("\n=== Confidence Level Stats ===")
cursor.execute("""
    SELECT 
        CASE 
            WHEN confidence >= 0.7 THEN 'High (>=70%)'
            WHEN confidence >= 0.5 THEN 'Medium (50-70%)'
            ELSE 'Low (<50%)'
        END as level,
        COUNT(*) as total,
        SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) as correct
    FROM predictions
    WHERE is_correct IS NOT NULL AND confidence IS NOT NULL
    GROUP BY level
    ORDER BY level
""")
for row in cursor.fetchall():
    rate = row[2] / row[1] * 100 if row[1] > 0 else 0
    print(f"  {row[0]}: {row[1]} total, {row[2]} correct, {rate:.1f}%")

conn.close()
