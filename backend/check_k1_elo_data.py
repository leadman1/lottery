# -*- coding: utf-8 -*-
"""
检查team_elo_round表中的K联赛数据
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('检查team_elo_round表:')
print('=' * 60)

# 检查K联赛数据
print('\n【K联赛数据】')
c.execute('SELECT COUNT(*) FROM team_elo_round WHERE league_code="K1"')
print(f'  K1: {c.fetchone()[0]}条')

c.execute('SELECT COUNT(*) FROM team_elo_round WHERE league_code="KLEAGUE"')
print(f'  KLEAGUE: {c.fetchone()[0]}条')

# 检查赛季分布
print('\n【K1赛季分布】')
c.execute('SELECT season, COUNT(*) FROM team_elo_round WHERE league_code="K1" GROUP BY season ORDER BY season')
for r in c.fetchall():
    print(f'  {r[0]}赛季: {r[1]}条')

# 检查球队分布
print('\n【K1球队分布】')
c.execute('SELECT team_name, COUNT(*) FROM team_elo_round WHERE league_code="K1" GROUP BY team_name ORDER BY team_name LIMIT 10')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]}条')

# 检查一场比赛的ELO
print('\n【蔚山HD的ELO记录】')
c.execute('''
    SELECT season, round_number, team_name, elo, match_date
    FROM team_elo_round
    WHERE league_code="K1" AND team_name LIKE "%蔚山%"
    ORDER BY match_date DESC
    LIMIT 5
''')
for r in c.fetchall():
    print(f'  {r[0]}赛季 {r[1]}轮: {r[2]}={r[3]}, 日期:{r[4]}')

# 检查历史表中的球队名称
print('\n【history_kleague中的球队名称】')
c.execute('SELECT DISTINCT home_team FROM history_kleague LIMIT 10')
for r in c.fetchall():
    print(f'  {r[0]}')

conn.close()
