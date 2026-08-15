# -*- coding: utf-8 -*-
"""
为所有联赛计算Elo数据
"""
import sqlite3
from datetime import datetime
import sys

sys.stdout.reconfigure(encoding='utf-8')

# Elo参数
INITIAL_ELO = 1500
K_FACTOR = 32
HOME_ADVANTAGE = 50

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
    
    # 删除旧的Elo数据
    c.execute('DELETE FROM team_elo_round WHERE league_code=? AND season=?', (league_code, season))
    
    # 收集所有球队
    teams = set()
    for m in matches:
        teams.add(m[1])
        teams.add(m[2])
    
    for team in teams:
        team_elo[team] = INITIAL_ELO
    
    # 计算Elo
    elo_records = []
    current_round = 0
    
    for match in matches:
        match_id, home_team, away_team, home_score, away_score, match_date = match
        
        # 检测轮次变化（简单按日期分组）
        if match_date:
            current_round += 1
        
        # 获取当前Elo
        home_elo = team_elo.get(home_team, INITIAL_ELO)
        away_elo = team_elo.get(away_team, INITIAL_ELO)
        
        # 计算期望得分
        def expected(rating_a, rating_b):
            return 1 / (1 + 10 ** ((rating_b - rating_a) / 400))
        
        # 主场优势
        home_elo_adj = home_elo + HOME_ADVANTAGE
        
        expected_home = expected(home_elo_adj, away_elo)
        expected_away = expected(away_elo, home_elo_adj)
        
        # 实际得分
        if home_score > away_score:
            actual_home, actual_away = 1, 0
        elif home_score < away_score:
            actual_home, actual_away = 0, 1
        else:
            actual_home, actual_away = 0.5, 0.5
        
        # 更新Elo
        new_home_elo = home_elo + K_FACTOR * (actual_home - expected_home)
        new_away_elo = away_elo + K_FACTOR * (actual_away - expected_away)
        
        team_elo[home_team] = new_home_elo
        team_elo[away_team] = new_away_elo
        
        # 记录每轮Elo
        for team, elo in team_elo.items():
            elo_records.append((
                league_code, season, team, round_num, elo, match_date
            ))
        
        # 每场比赛后也记录一次（方便后续取最大值）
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
    
    # 获取所有联赛代码
    c.execute("SELECT DISTINCT league_code FROM league_match ORDER BY league_code")
    leagues = [r[0] for r in c.fetchall()]
    
    print('找到 {} 个联赛'.format(len(leagues)))
    
    total_calculated = 0
    
    for league_code in leagues:
        # 跳过杯赛（欧冠、欧联）
        if league_code in ['UCL', 'UEL']:
            print('跳过杯赛: {}'.format(league_code))
            continue
        
        # 获取该联赛的所有赛季
        c.execute('SELECT DISTINCT season FROM league_match WHERE league_code=? ORDER BY season', (league_code,))
        seasons = [r[0] for r in c.fetchall()]
        
        for season in seasons:
            count = calculate_elo(db_path, league_code, season)
            if count > 0:
                print('  {} {}赛季: {}场比赛'.format(league_code, season, count))
                total_calculated += count
    
    conn.close()
    print('\n完成！共计算 {} 场比赛的Elo数据'.format(total_calculated))

if __name__ == '__main__':
    main()
