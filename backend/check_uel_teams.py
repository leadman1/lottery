# -*- coding: utf-8 -*-
import sqlite3

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 检查UEL 2020赛季的球队
print('=== UEL 2020赛季球队 ===')
c.execute('''
    SELECT DISTINCT home_team as team 
    FROM league_match 
    WHERE league_code='UEL' AND season='2020'
    UNION
    SELECT DISTINCT away_team as team 
    FROM league_match 
    WHERE league_code='UEL' AND season='2020'
''')
teams = [r[0] for r in c.fetchall()]
print('共 {} 支球队'.format(len(teams)))
for t in teams[:10]:
    print('  {}'.format(t))

# 检查UEL team_season_stats 2020的球队
print('\n=== team_season_stats UEL 2020 ===')
c.execute('''
    SELECT team_name, COUNT(*) as cnt
    FROM team_season_stats 
    WHERE league_code='UEL' AND season='2020'
    GROUP BY team_name
    LIMIT 10
''')
for r in c.fetchall():
    print('  {}: {}条'.format(r[0], r[1]))

conn.close()
