"""检查EV字段是否存入数据库"""
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 检查predictions表结构
cursor.execute('PRAGMA table_info(predictions)')
print('EV相关字段:')
for col in cursor.fetchall():
    if 'ev' in col[1].lower():
        print(f'  {col[1]} ({col[2]})')

# 检查ev相关字段的数据
cursor.execute('SELECT id, ev, ev_pass FROM predictions WHERE ev IS NOT NULL LIMIT 5')
print('\n示例数据:')
print('ID     EV        ev_pass')
for row in cursor.fetchall():
    ev_val = f'{row[1]:.2%}' if row[1] else 'NULL'
    print(f'{row[0]:<7} {ev_val:<10} {row[2]}')

# 统计通过ev_pass的数量
cursor.execute('SELECT COUNT(*), SUM(CASE WHEN ev_pass = 1 THEN 1 ELSE 0 END) FROM predictions WHERE ev IS NOT NULL')
total, passing = cursor.fetchone()
print(f'\n总计: {total}条, 通过EV门禁: {passing}条')

conn.close()
