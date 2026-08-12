# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 检查2025赛季第5轮积分榜
print('=== 2025赛季第5轮积分榜 ===')
cursor.execute('''
    SELECT position, team_name, points, played, wins, draws, losses, goals_for, goals_against, goal_diff
    FROM team_season_stats
    WHERE league_code='K1' AND season='2025' AND round_number=5
    ORDER BY position
''')
print(f"{'排名':<4} {'球队':<10} {'积分':<4} {'赛':<3} {'胜':<3} {'平':<3} {'负':<3} {'进':<4} {'失':<4} {'净':<4}")
print('-' * 60)
for row in cursor.fetchall():
    print(f"{row[0]:<4} {row[1]:<10} {row[2]:<4} {row[3]:<3} {row[4]:<3} {row[5]:<3} {row[6]:<3} {row[7]:<4} {row[8]:<4} {row[9]:<4}")

# 检查2025赛季最后一轮积分榜
print('\n=== 2025赛季最后一轮积分榜 ===')
cursor.execute('''
    SELECT MAX(round_number) FROM team_season_stats WHERE league_code='K1' AND season='2025'
''')
max_round = cursor.fetchone()[0]
print(f'最后一轮: {max_round}')

cursor.execute('''
    SELECT position, team_name, points, played, wins, draws, losses, goals_for, goals_against, goal_diff
    FROM team_season_stats
    WHERE league_code='K1' AND season='2025' AND round_number=?
    ORDER BY position
''', (max_round,))
print(f"{'排名':<4} {'球队':<10} {'积分':<4} {'赛':<3} {'胜':<3} {'平':<3} {'负':<3} {'进':<4} {'失':<4} {'净':<4}")
print('-' * 60)
for row in cursor.fetchall():
    print(f"{row[0]:<4} {row[1]:<10} {row[2]:<4} {row[3]:<3} {row[4]:<3} {row[5]:<3} {row[6]:<3} {row[7]:<4} {row[8]:<4} {row[9]:<4}")

# 检查记录数
cursor.execute('SELECT COUNT(*) FROM team_season_stats WHERE league_code="K1"')
total = cursor.fetchone()[0]
print(f'\n总计: {total} 条积分榜记录')

conn.close()
