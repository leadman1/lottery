# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 检查每轮积分榜数据是否完整（应该每轮都有14支球队的记录）
print('=== 2025赛季各轮积分榜检查 ===')
cursor.execute('''
    SELECT round_number, COUNT(DISTINCT team_name) as team_count, 
           SUM(played) as total_played, SUM(wins + draws + losses) as calc_played
    FROM team_season_stats
    WHERE league_code='K1' AND season='2025'
    GROUP BY round_number
    ORDER BY round_number
    LIMIT 10
''')
print(f"{'轮次':<6} {'球队数':<8} {'总场次':<10} {'计算场次':<10} {'状态'}")
print('-' * 50)
for row in cursor.fetchall():
    status = '✓' if row[1] == 14 and row[2] == row[3] else '✗'
    print(f"第{row[0]:<4} {row[1]:<8} {row[2]:<10} {row[3]:<10} {status}")

# 检查积分榜数据是否正确（每赢一场+3分，平+1分）
print('\n=== 积分计算验证（第1-3轮）===')
for rnd in [1, 2, 3]:
    cursor.execute('''
        SELECT team_name, points, wins, draws, losses, (wins * 3 + draws) as calc_points
        FROM team_season_stats
        WHERE league_code='K1' AND season='2025' AND round_number=? AND points > 0
        ORDER BY position
    ''', (rnd,))
    print(f'\n第{rnd}轮:')
    print(f"{'球队':<12} {'积分':<6} {'胜':<4} {'平':<4} {'负':<4} {'计算积分':<8} {'状态'}")
    print('-' * 50)
    for row in cursor.fetchall():
        status = '✓' if row[1] == row[5] else '✗'
        print(f"{row[0]:<12} {row[1]:<6} {row[2]:<4} {row[3]:<4} {row[4]:<4} {row[5]:<8} {status}")

conn.close()
