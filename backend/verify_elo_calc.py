# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== 验证2020年K联赛ELO计算正确性 ===')
print()

# 第1轮所有比赛
print('【第1轮】')
c.execute('''
    SELECT match_date, home_team, away_team, home_score, away_score,
           home_elo_before, away_elo_before, elo_change_home
    FROM history_kleague 
    WHERE season=2020 AND round_number=1
    ORDER BY match_date
''')
r1_teams = {}
for row in c.fetchall():
    md, ht, at, hs, as_, heb, aeb, ech = row
    print(f'{md} {ht} vs {at}: {hs}-{as_}')
    print(f'  主:{heb:.1f}→{heb+ech:.1f} (变化{ech:.1f})')
    print(f'  客:{aeb:.1f}→{aeb-ech:.1f} (变化{-ech:.1f})')
    r1_teams[ht] = heb + ech
    r1_teams[at] = aeb - ech

print()
print('【第2轮】')
c.execute('''
    SELECT match_date, home_team, away_team, home_score, away_score,
           home_elo_before, away_elo_before, elo_change_home
    FROM history_kleague 
    WHERE season=2020 AND round_number=2
    ORDER BY match_date
''')
for row in c.fetchall():
    md, ht, at, hs, as_, heb, aeb, ech = row
    print(f'{md} {ht} vs {at}: {hs}-{as_}')
    print(f'  主队ELO计算: {heb:.1f} → {heb+ech:.1f}')
    print(f'  第1轮后ELO: {r1_teams.get(ht, "不存在"):.1f}')
    if abs(heb - r1_teams.get(ht, 0)) > 0.1:
        print(f'  ⚠️ ELO不匹配!')
    else:
        print(f'  ✓ ELO匹配')

conn.close()
