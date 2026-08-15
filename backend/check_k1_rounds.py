# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== 检查数据库数据 ===')

# 检查所有联赛
c.execute('SELECT DISTINCT league_code FROM history_kleague')
print('所有联赛:', [r[0] for r in c.fetchall()])

# 检查K1数据
c.execute('SELECT COUNT(*) FROM history_kleague WHERE league_code=?', ('K1',))
print(f'K1比赛数: {c.fetchone()[0]}')

# 查看K1数据样例
c.execute('SELECT season, round_number, match_date, home_team FROM history_kleague WHERE league_code=? LIMIT 15', ('K1',))
print('\nK1数据样例:')
for row in c.fetchall():
    print(f'  {row[0]}赛季 第{row[1]}轮 {row[2]} {row[3]}')

# 查看各赛季的轮次分布
print('\n=== 各赛季轮次分布 ===')
c.execute('''
    SELECT season, round_number, COUNT(*) as cnt
    FROM history_kleague
    WHERE league_code=?
    GROUP BY season, round_number
    ORDER BY season, round_number
''', ('K1',))

current_season = None
for row in c.fetchall():
    season, round_num, cnt = row
    if season != current_season:
        print(f'\n【{season}赛季】')
        current_season = season
    print(f'  第{round_num}轮: {cnt}场')

conn.close()
