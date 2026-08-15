# -*- coding: utf-8 -*-
import sqlite3

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 检查UEL积分榜数据异常原因
print('=== UEL积分榜异常分析 ===')
c.execute('''
    SELECT league_code, season, COUNT(DISTINCT team_name) as teams
    FROM team_season_stats
    WHERE league_code='UEL'
    GROUP BY league_code, season
''')
for r in c.fetchall():
    print('{} {}赛季: {}支球队'.format(r[0], r[1], r[2]))

# 检查UEL实际球队
print('\nUEL 2024赛季部分球队:')
c.execute('''
    SELECT DISTINCT team_name 
    FROM league_match 
    WHERE league_code='UEL' AND season='2024'
    LIMIT 20
''')
for r in c.fetchall():
    print('  {}'.format(r[0]))

# 检查UEL team_season_stats的球队
print('\nUEL team_season_stats 2024赛季球队:')
c.execute('''
    SELECT team_name 
    FROM team_season_stats 
    WHERE league_code='UEL' AND season='2024'
    LIMIT 20
''')
for r in c.fetchall():
    print('  {}'.format(r[0]))

conn.close()
