# -*- coding: utf-8 -*-
"""
检查2027赛季数据
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('检查2027赛季G2数据:')
print()

# 2027赛季比赛数据
c.execute('SELECT COUNT(*), SUM(CASE WHEN home_score IS NOT NULL THEN 1 ELSE 0 END) FROM history_g2 WHERE season="2027"')
total, with_score = c.fetchone()
print(f'2027赛季: 总{total}场, 有比分{with_score}场')

# 查看前5场
print()
print('前5场比赛:')
c.execute('SELECT match_date, round_name, home_team, away_team, home_score, away_score FROM history_g2 WHERE season="2027" LIMIT 5')
for r in c.fetchall():
    print(f'  {r[0]} {r[1]}: {r[2]} vs {r[3]} ({r[4]}-{r[5]})')

# 查看最后5场
print()
print('最后5场比赛:')
c.execute('SELECT match_date, round_name, home_team, away_team, home_score, away_score FROM history_g2 WHERE season="2027" ORDER BY match_date DESC LIMIT 5')
for r in c.fetchall():
    print(f'  {r[0]} {r[1]}: {r[2]} vs {r[3]} ({r[4]}-{r[5]})')

# 检查积分榜计算用的查询
print()
print('检查2027赛季球队:')
c.execute('''
    SELECT DISTINCT home_team FROM history_g2 WHERE season="2027" AND home_score IS NOT NULL
    UNION
    SELECT DISTINCT away_team FROM history_g2 WHERE season="2027" AND home_score IS NOT NULL
''')
teams = [r[0] for r in c.fetchall()]
print(f'有比分的球队数: {len(teams)}')

conn.close()
