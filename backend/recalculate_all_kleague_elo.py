# -*- coding: utf-8 -*-
"""
重新计算所有K联赛的ELO
"""
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

print('=' * 60)
print('重新计算所有K联赛ELO')
print('=' * 60)

DB_PATH = 'football_prediction_v2.db'
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

K_FACTOR = 32
HOME_ADVANTAGE = 50

# 清空所有K联赛ELO
print('\n【1. 清空旧数据】')
c.execute("DELETE FROM team_elo_round WHERE league_code='K1'")
conn.commit()
print('  已清空K联赛ELO数据')

# 获取所有K联赛比赛，按赛季和日期排序
print('\n【2. 获取所有比赛】')
c.execute('''
    SELECT id, season, round_number, match_date, home_team, away_team,
           home_score, away_score
    FROM history_kleague 
    WHERE home_score IS NOT NULL
    ORDER BY season, match_date, id
''')
matches = c.fetchall()
print(f'  共 {len(matches)} 场比赛')

# 计算ELO
print('\n【3. 计算ELO】')
team_elo = {}  # {(team_name, season): elo}
inserted = 0

for match in matches:
    match_id, season, round_num, match_date, home_team, away_team, home_score, away_score = match
    
    # 获取当前ELO
    key_home = (home_team, season)
    key_away = (away_team, season)
    
    if key_home not in team_elo:
        team_elo[key_home] = 1500
    if key_away not in team_elo:
        team_elo[key_away] = 1500
    
    home_elo_before = team_elo[key_home]
    away_elo_before = team_elo[key_away]
    
    # 主场优势
    home_elo_adjusted = home_elo_before + HOME_ADVANTAGE
    
    # 期望胜率
    expected_home = 1 / (1 + 10 ** ((away_elo_before - home_elo_adjusted) / 400))
    
    # 实际结果
    if home_score > away_score:
        actual_home = 1
    elif home_score < away_score:
        actual_home = 0
    else:
        actual_home = 0.5
    
    # ELO变化
    change = K_FACTOR * (actual_home - expected_home)
    home_elo_after = home_elo_before + change
    away_elo_after = away_elo_before - change
    
    # 更新history_kleague表
    c.execute('''
        UPDATE history_kleague 
        SET home_elo_before=?, away_elo_before=?, home_elo_after=?, away_elo_after=?,
            elo_change_home=?, elo_change_away=?
        WHERE id=?
    ''', (home_elo_before, away_elo_before, home_elo_after, away_elo_after,
          change, -change, match_id))
    
    # 插入team_elo_round
    c.execute('''
        INSERT INTO team_elo_round (league_code, season, round_number, round_name,
                                    match_date, team_name, elo)
        VALUES ('K1', ?, ?, ?, ?, ?, ?)
    ''', (season, round_num, None, match_date, home_team, home_elo_after))
    
    c.execute('''
        INSERT INTO team_elo_round (league_code, season, round_number, round_name,
                                    match_date, team_name, elo)
        VALUES ('K1', ?, ?, ?, ?, ?, ?)
    ''', (season, round_num, None, match_date, away_team, away_elo_after))
    
    # 更新内存
    team_elo[key_home] = home_elo_after
    team_elo[key_away] = away_elo_after
    
    inserted += 1

conn.commit()
print(f'  计算完成: {inserted} 场比赛')

# 验证
print('\n【4. 验证 - 2020年第1-3轮】')
c.execute('''
    SELECT match_date, round_number, home_team, away_team, home_score, away_score,
           home_elo_before, elo_change_home
    FROM history_kleague 
    WHERE season=2020 AND round_number <= 3
    ORDER BY match_date
    LIMIT 10
''')
print('  2020年第1-3轮:')
prev_rounds = set()
for row in c.fetchall():
    md, rn, ht, at, hs, as_, heb, ech = row
    if rn not in prev_rounds:
        print()
        print(f'  --- Round {rn} ---')
        prev_rounds.add(rn)
    print(f'    {md} {ht} vs {at}: {hs}-{as_}')
    print(f'      主:{heb:.1f}→{heb+ech:.1f} (变化{ech:.1f})')

# 2026年最新轮次
print('\n【5. 验证 - 2026年最新轮次】')
c.execute('''
    SELECT MAX(round_number) FROM history_kleague WHERE season=2026
''')
max_round = c.fetchone()[0]
print(f'  2026赛季最大轮次: {max_round}')

c.execute('''
    SELECT team_name, elo FROM team_elo_round
    WHERE league_code='K1' AND season='2026' AND round_number=?
    ORDER BY elo DESC
    LIMIT 5
''', (max_round,))
print(f'  第{max_round}轮ELO前5:')
for row in c.fetchall():
    print(f'    {row[0]}: {row[1]:.1f}')

conn.close()
print('\n完成!')
