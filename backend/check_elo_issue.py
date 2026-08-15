# -*- coding: utf-8 -*-
"""
详细检查Elo计算问题
"""
import sqlite3

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 检查Eredivisie Elo数据异常
print('=== Eredivisie 2020赛季Elo轮次分布 ===')
c.execute('''
    SELECT round_number, COUNT(*) as cnt
    FROM team_elo_round 
    WHERE league_code='EREDIVISIE' AND season='2020-2021'
    GROUP BY round_number
    ORDER BY round_number
    LIMIT 20
''')
for r in c.fetchall():
    print('  轮次 {}: {}条'.format(r[0], r[1]))

# 检查原始比赛数据
print('\n=== Eredivisie 2020赛季比赛日期分布 ===')
c.execute('''
    SELECT match_date, COUNT(*) as cnt
    FROM league_match 
    WHERE league_code='EREDIVISIE' AND season='2020-2021'
    GROUP BY match_date
    ORDER BY match_date
    LIMIT 20
''')
for r in c.fetchall():
    print('  {}: {}场'.format(r[0], r[1]))

# 检查J1 Elo数据
print('\n=== J1 2026赛季Elo轮次分布 ===')
c.execute('''
    SELECT round_number, COUNT(*) as cnt
    FROM team_elo_round 
    WHERE league_code='J1' AND season='2026'
    GROUP BY round_number
    ORDER BY round_number
    LIMIT 10
''')
for r in c.fetchall():
    print('  轮次 {}: {}条'.format(r[0], r[1]))

# 检查K1 Elo数据（正常参考）
print('\n=== K1 2026赛季Elo轮次分布 ===')
c.execute('''
    SELECT round_number, COUNT(*) as cnt
    FROM team_elo_round 
    WHERE league_code='K1' AND season='2026'
    GROUP BY round_number
    ORDER BY round_number
    LIMIT 10
''')
for r in c.fetchall():
    print('  轮次 {}: {}条'.format(r[0], r[1]))

conn.close()
