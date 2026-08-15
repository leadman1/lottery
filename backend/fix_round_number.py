# -*- coding: utf-8 -*-
import sqlite3
import re
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== 修复league_match中的round_number ===')

def extract_round_num(round_name):
    """从轮次名称提取数字"""
    if not round_name:
        return 1
    match = re.search(r'(\d+)', str(round_name))
    if match:
        return int(match.group(1))
    return 1

# 获取所有K1记录
c.execute('SELECT id, round_name FROM history_kleague WHERE league_code=?', ('K1',))
records = c.fetchall()
print(f'待处理记录: {len(records)}')

# 更新每条记录的round_number
for record_id, round_name in records:
    round_num = extract_round_num(round_name)
    c.execute('UPDATE league_match SET round_number=? WHERE match_id=?', (round_num, f'K1_{record_id}'))

conn.commit()
print('更新完成!')

# 验证
print('\n=== 验证2026赛季轮次 ===')
c.execute('''
    SELECT round_name, COUNT(*)
    FROM league_match
    WHERE league_code=? AND season='2026'
    GROUP BY round_name
    ORDER BY round_number
''', ('K1',))
for row in c.fetchall():
    print(f'  {row[0]}: {row[1]}场')

conn.close()
