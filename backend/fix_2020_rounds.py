# -*- coding: utf-8 -*-
"""
修正2020年K联赛的round_number
按实际比赛日期重新分配轮次
"""
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

print('=' * 60)
print('修正2020年K联赛round_number')
print('=' * 60)

DB_PATH = 'football_prediction_v2.db'
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

# 1. 获取2020年所有比赛，按日期排序
print('\n【1. 获取2020年所有比赛】')
c.execute('''
    SELECT id, match_date, round_number, home_team, away_team
    FROM history_kleague 
    WHERE season=2020
    ORDER BY match_date, id
''')
matches = c.fetchall()
print(f'  共 {len(matches)} 场比赛')

# 2. 按日期分组，分配新的round_number
print('\n【2. 重新分配round_number】')
current_date = None
current_round = 0
updates = []

for match_id, match_date, old_round, home_team, away_team in matches:
    if match_date != current_date:
        current_date = match_date
        current_round += 1
    
    updates.append((current_round, match_id))
    if old_round != current_round:
        print(f'  {match_date}: Round {old_round} → {current_round} ({home_team} vs {away_team})')

# 3. 批量更新
print('\n【3. 更新数据库】')
c.executemany('UPDATE history_kleague SET round_number=? WHERE id=?', updates)
conn.commit()
print(f'  已更新 {len(updates)} 条记录')

# 4. 验证
print('\n【4. 验证更新结果】')
c.execute('''
    SELECT round_number, COUNT(*) as cnt, MIN(match_date), MAX(match_date)
    FROM history_kleague 
    WHERE season=2020
    GROUP BY round_number
    ORDER BY round_number
    LIMIT 25
''')
print('  新round_number分布:')
for row in c.fetchall():
    rn, cnt, min_d, max_d = row
    print(f'    Round {rn}: {cnt}场 ({min_d} ~ {max_d})')

# 5. 重新计算ELO
print('\n【5. 重新计算ELO】')
print('  清空旧ELO数据...')
c.execute("DELETE FROM team_elo_round WHERE league_code='K1' AND season='2020'")

# 获取所有2020年比赛
c.execute('''
    SELECT id, round_number, match_date, home_team, away_team,
           home_score, away_score
    FROM history_kleague 
    WHERE season=2020
    ORDER BY match_date, id
''')
matches = c.fetchall()
print(f'  重新计算 {len(matches)} 场比赛的ELO...')

K_FACTOR = 32
HOME_ADVANTAGE = 50
team_elo = {}

def get_elo(team_name, season):
    key = (team_name, season)
    if key not in team_elo:
        team_elo[key] = 1500
    return team_elo[key]

inserted = 0
for match in matches:
    match_id, round_num, match_date, home_team, away_team, home_score, away_score = match
    
    if home_score is None or away_score is None:
        continue
    
    # 获取当前ELO
    home_elo_before = get_elo(home_team, '2020')
    away_elo_before = get_elo(away_team, '2020')
    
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
        VALUES ('K1', '2020', ?, ?, ?, ?, ?)
    ''', (round_num, None, match_date, home_team, home_elo_after))
    
    c.execute('''
        INSERT INTO team_elo_round (league_code, season, round_number, round_name,
                                    match_date, team_name, elo)
        VALUES ('K1', '2020', ?, ?, ?, ?, ?)
    ''', (round_num, None, match_date, away_team, away_elo_after))
    
    # 更新内存
    team_elo[(home_team, '2020')] = home_elo_after
    team_elo[(away_team, '2020')] = away_elo_after
    
    inserted += 1

conn.commit()
print(f'  计算完成: {inserted} 场比赛')

# 6. 最终验证
print('\n【6. 最终验证 - 2020年第1轮和第2轮】')
c.execute('''
    SELECT match_date, home_team, away_team, home_score, away_score,
           home_elo_before, elo_change_home
    FROM history_kleague 
    WHERE season=2020 AND round_number IN (1, 2)
    ORDER BY match_date
    LIMIT 20
''')
print('  第1-2轮比赛:')
prev_elo = {}
for row in c.fetchall():
    md, ht, at, hs, as_, heb, ech = row
    print(f'  {md} Round2: {ht} vs {at}: {hs}-{as_}')
    print(f'    主:{heb:.1f}→{heb+ech:.1f} (变化{ech:.1f})')

conn.close()
print('\n修正完成!')
