# -*- coding: utf-8 -*-
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 检查2025赛季第1轮和第5轮的积分榜
for rnd in [1, 5]:
    print(f'\n=== 第{rnd}轮积分榜 ===')
    cursor.execute('''
        SELECT position, team_name, points, played, wins, draws, losses, goals_for, goals_against, goal_diff
        FROM team_season_stats
        WHERE league_code='K1' AND season='2025' AND round_number=?
        ORDER BY position
    ''', (rnd,))
    print(f"{'排名':<4} {'球队':<12} {'积分':<4} {'赛':<3} {'胜':<3} {'平':<3} {'负':<3} {'进':<4} {'失':<4} {'净':<4}")
    print('-' * 60)
    for row in cursor.fetchall():
        print(f'{row[0]:<4} {row[1]:<12} {row[2]:<4} {row[3]:<3} {row[4]:<3} {row[5]:<3} {row[6]:<3} {row[7]:<4} {row[8]:<4} {row[9]:<4}')

# 检查总记录数
cursor.execute("SELECT COUNT(*) FROM team_season_stats WHERE league_code='K1'")
print(f'\n总记录数: {cursor.rowcount if hasattr(cursor, "rowcount") else "N/A"}')
cursor.execute("SELECT DISTINCT round_number FROM team_season_stats WHERE league_code='K1' AND season='2025' ORDER BY round_number")
rounds = cursor.fetchall()
print(f'2025赛季轮次: {[r[0] for r in rounds]}')

conn.close()
