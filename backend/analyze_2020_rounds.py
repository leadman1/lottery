# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== 检查2020年K联赛round_number问题 ===')
print()

# 查看所有2020年比赛及其轮次分布
print('【2020年所有轮次分布】')
c.execute('''
    SELECT round_number, COUNT(*) as cnt, MIN(match_date), MAX(match_date)
    FROM history_kleague 
    WHERE season=2020
    GROUP BY round_number
    ORDER BY round_number
''')
for row in c.fetchall():
    rn, cnt, min_d, max_d = row
    print(f'  Round {rn}: {cnt}场 ({min_d} ~ {max_d})')

print()
print('【问题分析】')
print('  round_number=1包含了两个时间段的数据:')
print('    - 2020-05-08 ~ 05-10 (真正的第1轮, 6场)')
print('    - 2020-09-26 ~ 10-04 (实际是第17-18轮补赛)')

conn.close()
