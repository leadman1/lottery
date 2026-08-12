"""检查predicted_direction字段"""
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

print('=== predicted_direction values ===')
cursor.execute("""
    SELECT predicted_direction, COUNT(*)
    FROM predictions
    GROUP BY predicted_direction
""")
for row in cursor.fetchall():
    print(f'  [{row[0]}]: {row[1]}')

# Check directionMap keys
print('\n=== Expected direction values ===')
print('  home_win, draw, away_win')

conn.close()
