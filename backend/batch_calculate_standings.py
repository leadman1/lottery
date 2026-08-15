# -*- coding: utf-8 -*-
"""
批量计算所有联赛的积分榜数据
排除杯赛（UCL、UEL）
只统计常规赛（第X轮格式）
"""
import sqlite3
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

def calculate_standings(db_path, league_code, season):
    """计算单个联赛单个赛季的积分榜"""
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    # 获取该联赛该赛季常规赛比赛
    c.execute('''
        SELECT home_team, away_team, home_score, away_score, round_name
        FROM league_match
        WHERE league_code=? AND season=? 
        AND home_score IS NOT NULL
        AND round_name IS NOT NULL
        AND round_name LIKE '第%轮'
        ORDER BY round_name
    ''', (league_code, season))
    
    matches = c.fetchall()
    if not matches:
        conn.close()
        return 0, 0
    
    # 提取轮次数值
    def get_round_num(round_name):
        match = re.match(r'^第(\d+)轮$', round_name)
        return int(match.group(1)) if match else None
    
    # 初始化统计数据
    teams_stats = {}
    
    for match in matches:
        home_team, away_team, home_score, away_score, round_name = match
        round_num = get_round_num(round_name)
        if round_num is None:
            continue
        
        # 初始化球队
        for team in [home_team, away_team]:
            if team not in teams_stats:
                teams_stats[team] = {
                    'rounds': [],
                    'played': 0, 'wins': 0, 'draws': 0, 'losses': 0,
                    'goals_for': 0, 'goals_against': 0,
                    'home_played': 0, 'home_wins': 0, 'home_draws': 0, 'home_losses': 0,
                    'home_goals_for': 0, 'home_goals_against': 0,
                    'away_played': 0, 'away_wins': 0, 'away_draws': 0, 'away_losses': 0,
                    'away_goals_for': 0, 'away_goals_against': 0,
                }
        
        # 更新统计
        teams_stats[home_team]['played'] += 1
        teams_stats[away_team]['played'] += 1
        teams_stats[home_team]['home_played'] += 1
        teams_stats[away_team]['away_played'] += 1
        
        teams_stats[home_team]['goals_for'] += home_score
        teams_stats[home_team]['goals_against'] += away_score
        teams_stats[away_team]['goals_for'] += away_score
        teams_stats[away_team]['goals_against'] += home_score
        
        teams_stats[home_team]['home_goals_for'] += home_score
        teams_stats[home_team]['home_goals_against'] += away_score
        teams_stats[away_team]['away_goals_for'] += away_score
        teams_stats[away_team]['away_goals_against'] += home_score
        
        if home_score > away_score:
            teams_stats[home_team]['wins'] += 1
            teams_stats[home_team]['home_wins'] += 1
            teams_stats[away_team]['losses'] += 1
            teams_stats[away_team]['away_losses'] += 1
        elif home_score < away_score:
            teams_stats[away_team]['wins'] += 1
            teams_stats[away_team]['away_wins'] += 1
            teams_stats[home_team]['losses'] += 1
            teams_stats[home_team]['home_losses'] += 1
        else:
            teams_stats[home_team]['draws'] += 1
            teams_stats[home_team]['home_draws'] += 1
            teams_stats[away_team]['draws'] += 1
            teams_stats[away_team]['away_draws'] += 1
    
    # 计算最大轮次
    max_round = len(set(get_round_num(m[4]) for m in matches if get_round_num(m[4])))
    
    # 按轮次计算并保存积分榜
    processed_rounds = set()
    records_count = 0
    
    for match in matches:
        home_team, away_team, home_score, away_score, round_name = match
        round_num = get_round_num(round_name)
        if round_num is None or round_num in processed_rounds:
            continue
        processed_rounds.add(round_num)
        
        # 删除旧数据
        c.execute('''
            DELETE FROM team_season_stats 
            WHERE league_code=? AND season=? AND round_number=?
        ''', (league_code, season, round_num))
        
        # 计算到当前轮次的积分榜
        round_teams = {}
        for team, stats in teams_stats.items():
            # 统计该轮次之前的比赛
            played = 0
            wins = draws = losses = 0
            goals_for = goals_against = 0
            home_played = home_wins = home_draws = home_losses = 0
            home_gf = home_ga = 0
            away_played = away_wins = away_draws = away_losses = 0
            away_gf = away_ga = 0
            
            for m in matches:
                h, a, hs, as_, rn = m
                rn_num = get_round_num(rn)
                if rn_num is None or rn_num > round_num:
                    continue
                if h == team or a == team:
                    is_home = (h == team)
                    played += 1
                    goals_for += hs if is_home else as_
                    goals_against += as_ if is_home else hs
                    
                    if is_home:
                        home_played += 1
                        home_gf += hs
                        home_ga += as_
                        if hs > as_:
                            wins += 1; home_wins += 1
                        elif hs < as_:
                            losses += 1; home_losses += 1
                        else:
                            draws += 1; home_draws += 1
                    else:
                        away_played += 1
                        away_gf += as_
                        away_ga += hs
                        if as_ > hs:
                            wins += 1; away_wins += 1
                        elif as_ < hs:
                            losses += 1; away_losses += 1
                        else:
                            draws += 1; away_draws += 1
            
            points = wins * 3 + draws
            goal_diff = goals_for - goals_against
            
            round_teams[team] = {
                'played': played, 'wins': wins, 'draws': draws, 'losses': losses,
                'points': points, 'goals_for': goals_for, 'goals_against': goals_against,
                'goal_diff': goal_diff,
                'home_played': home_played, 'home_wins': home_wins, 'home_draws': home_draws, 'home_losses': home_losses,
                'home_goals_for': home_gf, 'home_goals_against': home_ga,
                'away_played': away_played, 'away_wins': away_wins, 'away_draws': away_draws, 'away_losses': away_losses,
                'away_goals_for': away_gf, 'away_goals_against': away_ga,
            }
        
        # 按积分排序
        sorted_teams = sorted(round_teams.items(), key=lambda x: (-x[1]['points'], -x[1]['goal_diff'], -x[1]['goals_for']))
        
        # 保存积分榜
        for position, (team, stats) in enumerate(sorted_teams, 1):
            c.execute('''
                INSERT INTO team_season_stats 
                (league_code, season, team_name, round_number, position, points, played, wins, draws, losses,
                 goals_for, goals_against, goal_diff,
                 home_played, home_wins, home_draws, home_losses, home_goals_for, home_goals_against,
                 away_played, away_wins, away_draws, away_losses, away_goals_for, away_goals_against,
                 elo_rating, elo_initial, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
            ''', (
                league_code, season, team, round_num, position, stats['points'], stats['played'],
                stats['wins'], stats['draws'], stats['losses'],
                stats['goals_for'], stats['goals_against'], stats['goal_diff'],
                stats['home_played'], stats['home_wins'], stats['home_draws'], stats['home_losses'],
                stats['home_goals_for'], stats['home_goals_against'],
                stats['away_played'], stats['away_wins'], stats['away_draws'], stats['away_losses'],
                stats['away_goals_for'], stats['away_goals_against'],
                1500, 1500
            ))
            records_count += 1
    
    conn.commit()
    conn.close()
    return len(matches), records_count

def main():
    db_path = 'football_prediction_v2.db'
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    # 杯赛列表（排除）
    cup_leagues = ['UCL', 'UEL']
    
    # 获取所有联赛代码
    c.execute("SELECT DISTINCT league_code FROM league_match ORDER BY league_code")
    leagues = [r[0] for r in c.fetchall()]
    
    print('找到 {} 个联赛'.format(len(leagues)))
    
    total_matches = 0
    total_records = 0
    
    for league_code in leagues:
        if league_code in cup_leagues:
            print('跳过杯赛: {}'.format(league_code))
            continue
        
        c.execute('SELECT DISTINCT season FROM league_match WHERE league_code=? ORDER BY season', (league_code,))
        seasons = [r[0] for r in c.fetchall()]
        
        for season in seasons:
            matches, records = calculate_standings(db_path, league_code, season)
            if matches > 0:
                print('  {} {}赛季: {}场比赛, {}条记录'.format(league_code, season, matches, records))
                total_matches += matches
                total_records += records
    
    conn.close()
    print('\n完成！共处理 {} 场比赛，生成 {} 条积分榜记录'.format(total_matches, total_records))

if __name__ == '__main__':
    main()
