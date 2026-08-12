# -*- coding: utf-8 -*-
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 检查第2轮比赛日期
print('=== 第2轮比赛日期 ===')
cursor.execute('''
    SELECT DISTINCT match_date
    FROM league_match
    WHERE league_code='K1' AND season='2009' AND round_number=2
''')
for row in cursor.fetchall():
    print(f'  {row[0]}')

# 检查elo_log中蔚山现代的数据
print('\n=== 蔚山现代Elo日志 ===')
cursor.execute('''
    SELECT match_date, elo_before, elo_after, elo_change, opponent
    FROM team_elo_log
    WHERE league_code='K1' AND team_name='蔚山现代'
    ORDER BY match_date
    LIMIT 5
''')
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]:.1f} -> {row[2]:.1f} ({row[3]:+.1f}) vs {row[4]}')

# 检查第2轮比赛中蔚山现代的对手
print('\n=== 第2轮蔚山现代比赛 ===')
cursor.execute('''
    SELECT m.round_number, m.match_date, m.home_team, m.away_team, m.home_score, m.away_score
    FROM league_match m
    WHERE m.league_code='K1' AND m.season='2009' AND m.round_number=2
    AND (m.home_team='蔚山现代' OR m.away_team='蔚山现代')
''')
for row in cursor.fetchall():
    print(f'  {row[0]}轮 {row[1]}: {row[2]} vs {row[3]} | {row[4]}-{row[5]}')

# 检查elo_log中第2轮的蔚山现代
print('\n=== Elo日志中第2轮蔚山现代 ===')
cursor.execute('''
    SELECT match_date, elo_before, elo_after, round_number
    FROM team_elo_log
    WHERE league_code='K1' AND team_name='蔚山现代' AND round_number=2
''')
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]:.1f} -> {row[2]:.1f} (round {row[3]})')

conn.close()
