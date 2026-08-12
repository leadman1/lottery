"""检查预测记录的EV分布"""
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 检查新记录的EV
cursor.execute('''
SELECT id, predicted_direction, confidence, ev, ev_pass
FROM predictions 
ORDER BY id DESC 
LIMIT 20
''')

print('最新20条预测记录:')
print(f'{"ID":<6} {"方向":<10} {"置信度":<10} {"EV":<10} {"EV门禁":<8}')
print('-' * 50)
for row in cursor.fetchall():
    print(f'{row[0]:<6} {str(row[1] or "无"):<10} {row[2] or 0:<10.2%} {row[3] or 0:<10.2%} {str(row[4]):<8}')

# 统计EV分布
cursor.execute('''
SELECT 
    CASE 
        WHEN ev > 0 AND ev < 0.25 THEN '0-25% (通过)'
        WHEN ev >= 0.25 THEN '25%+ (不通过)'
        WHEN ev <= 0 THEN '<=0 (不通过)'
        ELSE '无EV'
    END as ev_range,
    COUNT(*) as cnt
FROM predictions
GROUP BY ev_range
ORDER BY cnt DESC
''')
print('\nEV门禁分布:')
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]}条')

# 检查ev_pass=True的记录
cursor.execute('SELECT COUNT(*) FROM predictions WHERE ev_pass = 1')
print(f'\n通过EV门禁: {cursor.fetchone()[0]}条')

conn.close()
