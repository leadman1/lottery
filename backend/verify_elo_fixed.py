# -*- coding: utf-8 -*-
"""
验证Elo数据是否正常
"""
import sqlite3

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 检查Eredivisie Elo数据
print('=== Eredivisie 2020赛季Elo轮次分布（修复后）===')
c.execute('''
    SELECT round_number, COUNT(DISTINCT team_name) as teams, COUNT(*) as records
    FROM team_elo_round 
    WHERE league_code='EREDIVISIE' AND season='2020-2021'
    GROUP BY round_number
    ORDER BY round_number
    LIMIT 20
''')
for r in c.fetchall():
    print('  轮次 {}: {}支球队, {}条记录'.format(r[0], r[1], r[2]))

# 检查J1 Elo数据
print('\n=== J1 2026赛季Elo轮次分布（修复后）===')
c.execute('''
    SELECT round_number, COUNT(DISTINCT team_name) as teams, COUNT(*) as records
    FROM team_elo_round 
    WHERE league_code='J1' AND season='2026'
    GROUP BY round_number
    ORDER BY round_number
    LIMIT 10
''')
for r in c.fetchall():
    print('  轮次 {}: {}支球队, {}条记录'.format(r[0], r[1], r[2]))

# 检查K1 Elo数据
print('\n=== K1 2026赛季Elo轮次分布（修复后）===')
c.execute('''
    SELECT round_number, COUNT(DISTINCT team_name) as teams, COUNT(*) as records
    FROM team_elo_round 
    WHERE league_code='K1' AND season='2026'
    GROUP BY round_number
    ORDER BY round_number
    LIMIT 10
''')
for r in c.fetchall():
    print('  轮次 {}: {}支球队, {}条记录'.format(r[0], r[1], r[2]))

# 检查EPL Elo数据
print('\n=== EPL 2025-2026赛季Elo轮次分布 ===')
c.execute('''
    SELECT round_number, COUNT(DISTINCT team_name) as teams, COUNT(*) as records
    FROM team_elo_round 
    WHERE league_code='EPL' AND season='2025-2026'
    GROUP BY round_number
    ORDER BY round_number
    LIMIT 10
''')
for r in c.fetchall():
    print('  轮次 {}: {}支球队, {}条记录'.format(r[0], r[1], r[2]))

conn.close()
