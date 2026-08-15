import sqlite3
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

db_path = r"e:\AI编程\彩票系统V1.0（qoder）\backend\football_prediction.db"

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("=== Predictions Table Analysis ===")
cursor.execute("SELECT COUNT(*) FROM predictions")
print(f"Total predictions: {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM predictions WHERE is_correct IS NOT NULL")
print(f"With is_correct set: {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM predictions WHERE is_correct = 1")
print(f"Correct predictions: {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM predictions WHERE is_correct = 0")
print(f"Incorrect predictions: {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM predictions WHERE confidence IS NOT NULL")
print(f"With confidence: {cursor.fetchone()[0]}")

print("\n=== Sample predictions with is_correct ===")
cursor.execute("""
    SELECT id, match_id, recommendation, is_correct, confidence, 
           home_win_prob, draw_prob, away_win_prob
    FROM predictions 
    WHERE is_correct IS NOT NULL
    LIMIT 10
""")
for row in cursor.fetchall():
    print(f"  ID={row[0]}, Match={row[1]}, Rec={row[2]}, Correct={row[3]}, Conf={row[4]}, Probs={row[5]:.2f}-{row[6]:.2f}-{row[7]:.2f}")

print("\n=== Sample predictions without is_correct ===")
cursor.execute("""
    SELECT id, match_id, recommendation, is_correct, confidence
    FROM predictions 
    WHERE is_correct IS NULL
    LIMIT 10
""")
for row in cursor.fetchall():
    print(f"  ID={row[0]}, Match={row[1]}, Rec={row[2]}, Correct={row[3]}, Conf={row[4]}")

# Check matches with predictions
print("\n=== Matches with predictions ===")
cursor.execute("""
    SELECT m.id, m.home_score, m.away_score, m.status, COUNT(p.id) as pred_count
    FROM matches m
    LEFT JOIN predictions p ON m.id = p.match_id
    GROUP BY m.id
    ORDER BY m.id DESC
""")
for row in cursor.fetchall():
    print(f"  Match {row[0]}: {row[1]}-{row[2]} ({row[3]}), {row[4]} predictions")

conn.close()
