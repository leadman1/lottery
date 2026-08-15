# -*- coding: utf-8 -*-
"""
计算德甲Elo和积分榜数据
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

INITIAL_ELO = 1500
K_FACTOR = 32
HOME_ADVANTAGE = 50

def expected(rating_a, rating_b):
    return 1 / (1 + 10 ** ((rating_b - rating_a) / 400))

def calculate_elo(db_path, league_code, season):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    c.execute('''
        SELECT id, home_team, away_team, home_score, away_score, match_date, round_number
        FROM league_match
        WHERE league_code=? AND season=? AND home_score IS NOT NULL
        ORDER BY round_number, match_date, id
    ''', (league_code, season))
    
    matches = c.fetchall()
    if not matches:
        conn.close()
        return 0
    
    team_elo = {}
    teams = set()
    for m in matches:
        teams.add(m[1])
        teams.add(m[2])
    for team in teams:
        team_elo[team] = INITIAL_ELO
    
    current_round = 0
    last_round = None
    
    for match in matches:
        match_id, home_team, away_team, home_score, away_score, match_date, round_number = match
        
        if last_round is not None and round_number != last_round:
            current_round += 1
        elif last_round is None:
            current_round = 1
        last_round = round_number
        
        home_elo = team_elo.get(home_team, INITIAL_ELO)
        away_elo = team_elo.get(away_team, INITIAL_ELO)
        home_elo_adj = home_elo + HOME_ADVANTAGE
        
        exp_home = expected(home_elo_adj, away_elo)
        exp_away = expected(away_elo, home_elo_adj)
        
        if home_score > away_score:
            actual_home, actual_away = 1, 0
        elif home_score < away_score:
            actual_home, actual_away = 0, 1
        else:
            actual_home, actual_away = 0.5, 0.5
        
        team_elo[home_team] = home_elo + K_FACTOR * (actual_home - exp_home)
        team_elo[away_team] = away_elo + K_FACTOR * (actual_away - exp_away)
        
        for team, elo in team_elo.items():
            c.execute('''
                INSERT INTO team_elo_round (league_code, season, team_name, round_number, elo, match_date)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (league_code, season, team, round_number, elo, match_date))
    
    conn.commit()
    conn.close()
    return len(matches)

def calculate_standings(db_path, league_code, season):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    c.execute('''
        SELECT home_team, away_team, home_score, away_score, round_number
        FROM league_match
        WHERE league_code=? AND season=? AND home_score IS NOT NULL
        ORDER BY round_number
    ''', (league_code, season))
    
    matches = c.fetchall()
    if not matches:
        conn.close()
        return 0
    
    teams_stats = {}
    processed_rounds = set()
    records_count = 0
    
    for match in matches:
        home_team, away_team, home_score, away_score, round_num = match
        
        if round_num in processed_rounds:
            continue
        processed_rounds.add(round_num)
        
        for team in [home_team, away_team]:
            if team not in teams_stats:
                teams_stats[team] = {'wins': 0, 'draws': 0, 'losses': 0, 'gf': 0, 'ga': 0}
        
        teams_stats[home_team]['gf'] += home_score
        teams_stats[home_team]['ga'] += away_score
        teams_stats[away_team]['gf'] += away_score
        teams_stats[away_team]['ga'] += home_score
        
        if home_score > away_score:
            teams_stats[home_team]['wins'] += 1
            teams_stats[away_team]['losses'] += 1
        elif home_score < away_score:
            teams_stats[away_team]['wins'] += 1
            teams_stats[home_team]['losses'] += 1
        else:
            teams_stats[home_team]['draws'] += 1
            teams_stats[away_team]['draws'] += 1
    
    max_round = max(processed_rounds) if processed_rounds else 0
    
    # 计算每轮积分榜
    for round_num in range(1, max_round + 1):
        # 统计到当前轮次的战绩
        round_stats = {}
        
        c.execute('''
            SELECT home_team, away_team, home_score, away_score
            FROM league_match
            WHERE league_code=? AND season=? AND round_number<=? AND home_score IS NOT NULL
        ''', (league_code, season, round_num))
        
        for home, away, hs, as_ in c.fetchall():
            for team in [home, away]:
                if team not in round_stats:
                    round_stats[team] = {'wins': 0, 'draws': 0, 'losses': 0, 'gf': 0, 'ga': 0}
            
            round_stats[home]['gf'] += hs
            round_stats[home]['ga'] += as_
            round_stats[away]['gf'] += as_
            round_stats[away]['ga'] += hs
            
            if hs > as_:
                round_stats[home]['wins'] += 1
                round_stats[away]['losses'] += 1
            elif hs < as_:
                round_stats[away]['wins'] += 1
                round_stats[home]['losses'] += 1
            else:
                round_stats[home]['draws'] += 1
                round_stats[away]['draws'] += 1
        
        sorted_teams = sorted(round_stats.items(), key=lambda x: (-(x[1]['wins']*3+x[1]['draws']), -(x[1]['gf']-x[1]['ga']), -x[1]['gf']))
        
        for pos, (team, stats) in enumerate(sorted_teams, 1):
            c.execute('''
                INSERT INTO team_season_stats 
                (league_code, season, team_name, round_number, position, points, played, wins, draws, losses,
                 goals_for, goals_against, goal_diff, elo_rating, elo_initial, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
            ''', (
                league_code, season, team, round_num, pos,
                stats['wins']*3 + stats['draws'],
                stats['wins'] + stats['draws'] + stats['losses'],
                stats['wins'], stats['draws'], stats['losses'],
                stats['gf'], stats['ga'], stats['gf'] - stats['ga'],
                INITIAL_ELO, INITIAL_ELO
            ))
            records_count += 1
    
    conn.commit()
    conn.close()
    return records_count

# 主程序
db_path = 'football_prediction_v2.db'
league_code = 'BUNDESLIGA'
season = '2025-2026'

print('计算德甲Elo数据...')
elo_count = calculate_elo(db_path, league_code, season)
print('Elo计算完成！共 {} 条记录'.format(elo_count))

print('\n计算德甲积分榜...')
standings_count = calculate_standings(db_path, league_code, season)
print('积分榜计算完成！共 {} 条记录'.format(standings_count))

# 验证
conn = sqlite3.connect(db_path)
c = conn.cursor()
c.execute('SELECT COUNT(DISTINCT team_name) FROM team_elo_round WHERE league_code=?', (league_code,))
print('\n球队数: {}'.format(c.fetchone()[0]))
conn.close()
