"""检查recommendation字段内容"""
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# Check star classification only
print('=== Star classification ===')
cursor.execute("""
    SELECT 
        CASE 
            WHEN recommendation LIKE '%5star%' THEN '5star'
            WHEN recommendation LIKE '%4star%' THEN '4star'
            WHEN recommendation LIKE '%3star%' THEN '3star'
            ELSE 'other'
        END as level,
        COUNT(*)
    FROM predictions
    WHERE recommendation IS NOT NULL
    GROUP BY level
""")
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]}')

# Count empty recommendation
cursor.execute("""
    SELECT COUNT(*) FROM predictions 
    WHERE recommendation IS NULL OR recommendation = ''
""")
empty = cursor.fetchone()[0]
print(f'\nEmpty recommendation: {empty}')

conn.close()
