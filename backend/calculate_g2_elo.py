# -*- coding: utf-8 -*-
"""
计算德乙Elo数据
"""
import sqlite3
import re
import sys
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = 'football_prediction_v2.db'

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print('计算德乙Elo数据:')
print('=' * 60)

# 初始化Elo
ELO_INITIAL = 1500.0
K_FACTOR = 32
HOME_ADVANTAGE = 50

# 获取所有球队列表
teams = set()
c.execute('SELECT DISTINCT home_team FROM history_g2')
for r in c.fetchall():
    teams.add(r[0])
c.execute('SELECT DISTINCT away_team FROM history_g2')
for r in c.fetchall():
    teams.add(r[0])

print(f'球队数: {len(teams)}')

# 初始化球队Elo
team_elo = {team: ELO_INITIAL for team in teams}

# 获取所有比赛（按日期排序）
c.execute('''
    SELECT season, match_date, round_number, round_name, 
           home_team, away_team, home_score, away_score
    FROM history_g2
    ORDER BY match_date ASC
''')
matches = c.fetchall()

print(f'比赛数: {len(matches)}')

# 按赛季处理
current_season = None
for match in matches:
    season, match_date, round_num, round_name, home, away, home_score, away_score = match
    
    # 新赛季开始，重置Elo
    if season != current_season:
        if current_season is not None:
            # 保存上赛季最终Elo
            pass
        current_season = season
        print(f'\n处理{season}赛季...')
    
    # 只处理已完成的比赛
    if home_score is None or away_score is None:
        continue
    
    # 获取当前Elo
    home_elo = team_elo.get(home, ELO_INITIAL)
    away_elo = team_elo.get(away, ELO_INITIAL)
    
    # 计算期望得分
    def expected(rating_a, rating_b):
        return 1 / (1 + 10 ** ((rating_b - rating_a) / 400))
    
    home_expected = expected(home_elo, away_elo - HOME_ADVANTAGE)
    away_expected = expected(away_elo, home_elo + HOME_ADVANTAGE)
    
    # 实际得分
    if home_score > away_score:
        home_actual, away_actual = 1.0, 0.0
    elif home_score < away_score:
        home_actual, away_actual = 0.0, 1.0
    else:
        home_actual, away_actual = 0.5, 0.5
    
    # 更新Elo
    home_new = home_elo + K_FACTOR * (home_actual - home_expected)
    away_new = away_elo + K_FACTOR * (away_actual - away_expected)
    
    team_elo[home] = home_new
    team_elo[away] = away_new
    
    # 保存到team_elo_round
    c.execute('''
        INSERT INTO team_elo_round (league_code, season, round_number, team_name, elo, match_date)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', ('G2', season, round_num, home, home_new, match_date))
    
    c.execute('''
        INSERT INTO team_elo_round (league_code, season, round_number, team_name, elo, match_date)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', ('G2', season, round_num, away, away_new, match_date))
    
    # 同步到BUNDESLIGA2
    c.execute('''
        INSERT INTO team_elo_round (league_code, season, round_number, team_name, elo, match_date)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', ('BUNDESLIGA2', season, round_num, home, home_new, match_date))
    
    c.execute('''
        INSERT INTO team_elo_round (league_code, season, round_number, team_name, elo, match_date)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', ('BUNDESLIGA2', season, round_num, away, away_new, match_date))

conn.commit()

# 保存当前Elo到team_elo_current
print('\n保存当前Elo...')
now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
for team, elo in team_elo.items():
    # G2
    c.execute('''
        INSERT INTO team_elo_current (team_name, league_code, league_name, elo_rating, elo_initial, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (team, 'G2', '德乙', elo, ELO_INITIAL, now, now))
    
    # BUNDESLIGA2
    c.execute('''
        INSERT INTO team_elo_current (team_name, league_code, league_name, elo_rating, elo_initial, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (team, 'BUNDESLIGA2', '德乙', elo, ELO_INITIAL, now, now))

conn.commit()

# 验证
print('\n验证Elo数据:')
c.execute('SELECT COUNT(*) FROM team_elo_round WHERE league_code="G2"')
print(f'  team_elo_round G2: {c.fetchone()[0]}条')

c.execute('SELECT COUNT(*) FROM team_elo_current WHERE league_code="G2"')
print(f'  team_elo_current G2: {c.fetchone()[0]}条')

# 显示Elo排行
print('\nElo排行前5:')
c.execute('SELECT team_name, elo_rating FROM team_elo_current WHERE league_code="G2" ORDER BY elo_rating DESC LIMIT 5')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]:.1f}')

conn.close()

print('\n' + '=' * 60)
print('Elo计算完成！')
print('=' * 60)
