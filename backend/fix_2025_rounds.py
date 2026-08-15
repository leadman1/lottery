# -*- coding: utf-8 -*-
import sqlite3
import re
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== 修复2025赛季轮次编号 ===')

def extract_round_num(round_name):
    """区分不同组别分配不同的基准值"""
    if not round_name:
        return 1
    name = str(round_name)
    match = re.search(r'(\d+)', name)
    if not match:
        return 1
    num = int(match.group(1))
    
    if '冠军' in name:
        return 100 + num  # 冠军组 101-105
    elif '保级' in name:
        return 200 + num  # 保级组 201-205
    elif '附加赛' in name or '欧协联' in name:
        return 300 + num  # 附加赛 301-302
    else:
        return num  # 常规赛

# 修复2025赛季
c.execute('SELECT id, round_name FROM history_kleague WHERE league_code=? AND season=?', ('K1', '2025'))
records = c.fetchall()

for record_id, round_name in records:
    round_num = extract_round_num(round_name)
    c.execute('UPDATE league_match SET round_number=? WHERE match_id=?', (round_num, f'K1_{record_id}'))

conn.commit()

# 验证
print('\n2025赛季轮次排序:')
c.execute('SELECT round_name, round_number, COUNT(*) FROM league_match WHERE league_code=? AND season=? GROUP BY round_name ORDER BY round_number', ('K1', '2025'))
for row in c.fetchall():
    print(f'  {row[1]:3d} - {row[0]}: {row[2]}场')

conn.close()
print('\n修复完成!')
