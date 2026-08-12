"""
按联赛分析预测命中率
"""
import sqlite3
conn = sqlite3.connect('e:\\AI编程\\彩票系统V1.0（qoder）\\backend\\football_prediction_v2.db')
cursor = conn.cursor()

print('=== 按联赛分析预测命中率 ===')

cursor.execute("""
    SELECT 
        m.league,
        COUNT(*) as total,
        SUM(CASE WHEN p.is_correct = 1 THEN 1 ELSE 0 END) as correct
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    WHERE p.is_correct IS NOT NULL
      AND m.status = 'FINISHED'
    GROUP BY m.league
    HAVING total >= 3
    ORDER BY total DESC
""")

print('\n联赛          | 预测数 | 命中 | 命中率')
print('-' * 50)
for row in cursor.fetchall():
    rate = row[2]/row[1]*100 if row[1] > 0 else 0
    print(f'{row[0][:12]:12s} | {row[1]:6d} | {row[2]:4d} | {rate:6.1f}%')

# 检查样本量
cursor.execute("""
    SELECT COUNT(DISTINCT m.league) 
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    WHERE p.is_correct IS NOT NULL
""")
league_count = cursor.fetchone()[0]
print(f'\n涉及联赛数: {league_count}')

# 联赛间差异
cursor.execute("""
    SELECT 
        m.league,
        AVG(p.confidence) as avg_conf,
        SUM(CASE WHEN p.is_correct = 1 THEN 1 ELSE 0 END) * 1.0 / COUNT(*) as hit_rate
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    WHERE p.is_correct IS NOT NULL AND p.confidence IS NOT NULL
    GROUP BY m.league
    HAVING COUNT(*) >= 5
    ORDER BY hit_rate DESC
""")
print('\n联赛置信度与命中率对比:')
print('联赛          | 平均置信度 | 实际命中率 | 差异')
print('-' * 55)
for row in cursor.fetchall():
    diff = (row[2] - row[1]) * 100
    status = '[OK]' if abs(diff) < 15 else ('[高估]' if diff < 0 else '[低估]')
    print(f'{row[0][:12]:12s} | {row[1]*100:9.1f}% | {row[2]*100:9.1f}% | {diff:+6.1f}% {status}')

conn.close()
