# -*- coding: utf-8 -*-
"""
批量计算所有联赛的Elo数据
排除杯赛（UCL、UEL）
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

# Elo参数
INITIAL_ELO = 1500
K_FACTOR = 32
HOME_ADVANTAGE = 50

def expected(rating_a, rating_b):
    return 1 / (1 + 10 ** ((rating_b - rating_a) / 400))

def calculate_elo(db_path, league_code, season):
    """计算单个联赛单个赛季的Elo"""
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    # 获取该联赛该赛季的比赛（按日期排序）
    c.execute('''
        SELECT id, home_team, away_team, home_score, away_score, match_date
        FROM league_match
        WHERE league_code=? AND season=? AND home_score IS NOT NULL
        ORDER BY match_date, id
    ''', (league_code, season))
    
    matches = c.fetchall()
    if not matches:
        conn.close()
        return 0
    
    # 初始化球队Elo
    team_elo = {}
    
    # 收集所有球队
    teams = set()
    for m in matches:
        teams.add(m[1])
        teams.add(m[2])
    
    for team in teams:
        team_elo[team] = INITIAL_ELO
    
    # 计算每场比赛后的Elo
    current_round = 0
    last_date = None
    
    for match in matches:
        match_id, home_team, away_team, home_score, away_score, match_date = match
        
        # 检测轮次变化（按日期分组）
        if last_date and match_date != last_date:
            current_round += 1
        elif last_date is None:
            current_round = 1
        last_date = match_date
        
        # 获取当前Elo
        home_elo = team_elo.get(home_team, INITIAL_ELO)
        away_elo = team_elo.get(away_team, INITIAL_ELO)
        
        # 主场优势
        home_elo_adj = home_elo + HOME_ADVANTAGE
        
        exp_home = expected(home_elo_adj, away_elo)
        exp_away = expected(away_elo, home_elo_adj)
        
        # 实际得分
        if home_score > away_score:
            actual_home, actual_away = 1, 0
        elif home_score < away_score:
            actual_home, actual_away = 0, 1
        else:
            actual_home, actual_away = 0.5, 0.5
        
        # 更新Elo
        team_elo[home_team] = home_elo + K_FACTOR * (actual_home - exp_home)
        team_elo[away_team] = away_elo + K_FACTOR * (actual_away - exp_away)
        
        # 记录每轮Elo（每场比赛后都记录）
        for team, elo in team_elo.items():
            c.execute('''
                INSERT INTO team_elo_round (league_code, season, team_name, round_number, elo, match_date)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (league_code, season, team, current_round, elo, match_date))
    
    conn.commit()
    conn.close()
    return len(matches)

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
    
    total_calculated = 0
    
    for league_code in leagues:
        # 跳过杯赛
        if league_code in cup_leagues:
            print('跳过杯赛: {}'.format(league_code))
            continue
        
        # 获取该联赛的所有赛季
        c.execute('SELECT DISTINCT season FROM league_match WHERE league_code=? ORDER BY season', (league_code,))
        seasons = [r[0] for r in c.fetchall()]
        
        for season in seasons:
            # 先删除旧数据
            c.execute('DELETE FROM team_elo_round WHERE league_code=? AND season=?', (league_code, season))
            conn.commit()
            
            count = calculate_elo(db_path, league_code, season)
            if count > 0:
                print('  {} {}赛季: {}场比赛'.format(league_code, season, count))
                total_calculated += count
    
    conn.close()
    print('\n完成！共计算 {} 场比赛的Elo数据'.format(total_calculated))

if __name__ == '__main__':
    main()
