# -*- coding: utf-8 -*-
"""
导入日职数据到数据库
"""
import pandas as pd
import sqlite3
import os
import sys
import re
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8')

EXCEL_PATH = r"C:\Users\Administrator\WorkBuddy\20260524112247\日职_数据总表_2020-2027.xlsx"
DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

def extract_round_number(round_str):
    """从 '第1轮' 提取数字 1"""
    if not round_str:
        return None
    match = re.search(r'\d+', str(round_str))
    return int(match.group()) if match else None

def parse_score(score_str):
    """解析比分字符串 '2-3' -> (2, 3)"""
    if not score_str or pd.isna(score_str) or score_str == '待采集':
        return None, None
    try:
        parts = str(score_str).split('-')
        if len(parts) == 2:
            return int(parts[0]), int(parts[1])
    except:
        pass
    return None, None

def import_jleague():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    print("=" * 70)
    print("导入日职数据")
    print("=" * 70)
    
    # 1. 读取Excel
    print("\n【1. 读取Excel】")
    df = pd.read_excel(EXCEL_PATH)
    print(f"   总记录数: {len(df)}")
    
    # 2. 清空旧数据
    print("\n【2. 清空旧数据】")
    c.execute("DELETE FROM history_j1")
    c.execute("DELETE FROM league_season WHERE league_code='J1'")
    c.execute("DELETE FROM team_season_stats WHERE league_code='J1'")
    c.execute("DELETE FROM team_elo_round WHERE league_code='J1'")
    print("   已清空 history_j1, league_season, team_season_stats, team_elo_round")
    conn.commit()
    
    # 3. 导入数据
    print("\n【3. 导入比赛数据】")
    inserted = 0
    for _, row in df.iterrows():
        season = str(row['赛季']).strip()
        # 跳过 2026-2027 赛季
        if season == '2026-2027':
            continue
        
        round_num = extract_round_number(str(row['轮次']))
        round_name = str(row['轮次']).strip()
        match_date = str(row['比赛日期']).strip() if pd.notna(row['比赛日期']) else None
        match_time = str(row['开赛时间']).strip() if pd.notna(row['开赛时间']) else None
        home_team = str(row['主队']).strip() if pd.notna(row['主队']) else None
        away_team = str(row['客队']).strip() if pd.notna(row['客队']) else None
        
        home_score, away_score = parse_score(row['全场比分'])
        status = 'finished' if home_score is not None else 'scheduled'
        
        if home_team and away_team:
            c.execute('''
                INSERT INTO history_j1 (
                    season, round_number, round_name, match_date, match_time,
                    home_team, away_team, home_score, away_score, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (season, round_num, round_name, match_date, match_time,
                  home_team, away_team, home_score, away_score, status))
            inserted += 1
    
    conn.commit()
    print(f"   插入 {inserted} 条比赛记录")
    
    # 4. 添加赛季配置
    print("\n【4. 添加赛季配置】")
    seasons = df['赛季'].unique()
    for season in seasons:
        season = str(season).strip()
        if season == '2026-2027':
            continue
        c.execute('''
            INSERT INTO league_season (league_code, league_name, season, is_current, is_active)
            VALUES (?, ?, ?, ?, ?)
        ''', ('J1', '日职', season, 1 if season == '2026' else 0, 1))
    conn.commit()
    print(f"   添加 {len([s for s in seasons if str(s) != '2026-2027'])} 个赛季配置")
    
    # 5. 计算积分榜
    print("\n【5. 计算积分榜】")
    calculate_j1_standings(conn)
    
    # 6. 计算Elo
    print("\n【6. 计算Elo】")
    calculate_j1_elo(conn)
    
    # 7. 验证结果
    print("\n【7. 验证结果】")
    c.execute("SELECT season, COUNT(*) FROM history_j1 GROUP BY season ORDER BY season")
    for r in c.fetchall():
        print(f"   {r[0]}赛季: {r[1]}场")
    
    conn.close()
    print("\n" + "=" * 70)
    print("日职数据导入完成！")
    print("=" * 70)

def calculate_j1_standings(conn):
    """计算日职积分榜"""
    c = conn.cursor()
    
    # 获取所有比赛
    c.execute('''
        SELECT season, round_number, home_team, away_team, home_score, away_score
        FROM history_j1
        WHERE home_score IS NOT NULL
        ORDER BY season, round_number
    ''')
    
    from collections import defaultdict
    seasons_data = defaultdict(list)
    for row in c.fetchall():
        seasons_data[row[0]].append(row)
    
    total_inserted = 0
    for season, matches in sorted(seasons_data.items()):
        # 按轮次组织
        round_matches = defaultdict(list)
        for m in matches:
            if m[1]:
                round_matches[m[1]].append(m)
        
        team_stats = {}
        for round_num in sorted(round_matches.keys()):
            for match in round_matches[round_num]:
                home = match[2]
                away = match[3]
                home_score = match[4]
                away_score = match[5]
                
                # 初始化
                for team in [home, away]:
                    if team not in team_stats:
                        team_stats[team] = {'played': 0, 'wins': 0, 'draws': 0, 'losses': 0,
                                          'gf': 0, 'ga': 0, 'points': 0}
                
                # 更新统计
                team_stats[home]['played'] += 1
                team_stats[home]['gf'] += home_score
                team_stats[home]['ga'] += away_score
                team_stats[away]['played'] += 1
                team_stats[away]['gf'] += away_score
                team_stats[away]['ga'] += home_score
                
                if home_score > away_score:
                    team_stats[home]['wins'] += 1
                    team_stats[home]['points'] += 3
                    team_stats[away]['losses'] += 1
                elif home_score < away_score:
                    team_stats[away]['wins'] += 1
                    team_stats[away]['points'] += 3
                    team_stats[home]['losses'] += 1
                else:
                    team_stats[home]['draws'] += 1
                    team_stats[away]['draws'] += 1
                    team_stats[home]['points'] += 1
                    team_stats[away]['points'] += 1
            
            # 排序生成排名
            sorted_teams = sorted(team_stats.items(), 
                                 key=lambda x: (-x[1]['points'], 
                                              -(x[1]['gf'] - x[1]['ga']),
                                              -x[1]['gf']))
            
            for pos, (team, stats) in enumerate(sorted_teams, 1):
                c.execute('''
                    INSERT INTO team_season_stats (
                        league_code, season, round_number, position, team_name,
                        played, wins, draws, losses, goals_for, goals_against, goal_diff, points
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', ('J1', season, round_num, pos, team,
                      stats['played'], stats['wins'], stats['draws'], stats['losses'],
                      stats['gf'], stats['ga'], stats['gf'] - stats['ga'], stats['points']))
                total_inserted += 1
    
    conn.commit()
    print(f"   插入 {total_inserted} 条积分榜记录")

def calculate_j1_elo(conn):
    """计算日职Elo"""
    c = conn.cursor()
    
    INITIAL_ELO = 1500.0
    K_FACTOR = 32.0
    HOME_ADVANTAGE = 50.0
    REGRESSION_FACTOR = 0.90
    
    # 获取所有比赛
    c.execute('''
        SELECT season, round_number, match_date, home_team, away_team, home_score, away_score
        FROM history_j1
        WHERE home_score IS NOT NULL
        ORDER BY season, round_number
    ''')
    
    from collections import defaultdict
    seasons_data = defaultdict(list)
    for row in c.fetchall():
        seasons_data[row[0]].append(row)
    
    total_inserted = 0
    for season in sorted(seasons_data.keys()):
        matches = seasons_data[season]
        
        # 赛季初始Elo
        if season != '2020':
            prev_season = str(int(season) - 1)
            c.execute('''
                SELECT team_name, elo FROM team_elo_round 
                WHERE league_code='J1' AND season=? 
                AND round_number = (SELECT MAX(round_number) FROM team_elo_round WHERE season=? AND league_code='J1')
            ''', (prev_season, prev_season))
            prev_elo = {r[0]: r[1] for r in c.fetchall()}
            team_elo = {t: INITIAL_ELO * 0.1 + e * REGRESSION_FACTOR for t, e in prev_elo.items()}
        else:
            team_elo = {}
        
        # 按轮次处理
        round_matches = defaultdict(list)
        for m in matches:
            if m[1]:
                round_matches[m[1]].append(m)
        
        for round_num in sorted(round_matches.keys()):
            for match in round_matches[round_num]:
                home = match[3]
                away = match[4]
                
                for team in [home, away]:
                    if team not in team_elo:
                        team_elo[team] = INITIAL_ELO
            
            # 计算Elo变化
            elo_changes = {}
            for match in round_matches[round_num]:
                home = match[3]
                away = match[4]
                home_score = match[5]
                away_score = match[6]
                
                home_elo = team_elo.get(home, INITIAL_ELO)
                away_elo = team_elo.get(away, INITIAL_ELO)
                
                expected_home = 1 / (1 + 10 ** ((away_elo - home_elo - HOME_ADVANTAGE) / 400))
                
                if home_score > away_score:
                    actual_home, actual_away = 1.0, 0.0
                elif home_score < away_score:
                    actual_home, actual_away = 0.0, 1.0
                else:
                    actual_home, actual_away = 0.5, 0.5
                
                change_home = K_FACTOR * (actual_home - expected_home)
                change_away = K_FACTOR * (actual_away - (1 - expected_home))
                
                elo_changes[home] = change_home
                elo_changes[away] = change_away
                
                team_elo[home] = home_elo + change_home
                team_elo[away] = away_elo + change_away
            
            # 保存轮次Elo
            match_date = round_matches[round_num][0][2]
            for team, elo in team_elo.items():
                c.execute('''
                    INSERT INTO team_elo_round (league_code, season, round_number, team_name, elo, match_date)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', ('J1', season, round_num, team, round(elo, 1), match_date))
                total_inserted += 1
    
    conn.commit()
    print(f"   插入 {total_inserted} 条Elo记录")

if __name__ == '__main__':
    import_jleague()
