# -*- coding: utf-8 -*-
"""
检查2026赛季J1比赛数据排序
"""
import sqlite3
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print('2026赛季J1比赛数据排序检查:')
print('=' * 60)

# 检查2026赛季比赛数
c.execute('SELECT COUNT(*) FROM history_j1 WHERE season="2026"')
print(f'总比赛数: {c.fetchone()[0]}')

# 查看前10场比赛
print()
print('前10场比赛（按match_date, round_number排序）:')
c.execute('''
    SELECT match_date, round_number, home_team, away_team, home_score, away_score 
    FROM history_j1 
    WHERE season="2026"
    ORDER BY match_date ASC, round_number ASC
    LIMIT 10
''')
for r in c.fetchall():
    score = f'{r[4]}-{r[5]}' if r[4] is not None else '待定'
    print(f'  {r[0]} 第{r[1]}轮: {r[2]} vs {r[3]} ({score})')

# 查看最后10场比赛
print()
print('最后10场比赛:')
c.execute('''
    SELECT match_date, round_number, home_team, away_team, home_score, away_score 
    FROM history_j1 
    WHERE season="2026"
    ORDER BY match_date DESC, round_number DESC
    LIMIT 10
''')
for r in c.fetchall():
    score = f'{r[4]}-{r[5]}' if r[4] is not None else '待定'
    print(f'  {r[0]} 第{r[1]}轮: {r[2]} vs {r[3]} ({score})')

# 检查round_number分布
print()
print('轮次分布:')
c.execute('SELECT round_number, COUNT(*) FROM history_j1 WHERE season="2026" GROUP BY round_number ORDER BY round_number')
for r in c.fetchall():
    print(f'  第{r[0]}轮: {r[1]}场')

conn.close()
