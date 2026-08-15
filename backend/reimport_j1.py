# -*- coding: utf-8 -*-
"""
清空并重新导入日职J1数据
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

def extract_round_number(round_str, season=None):
    """从轮次字符串提取数字，支持2026赛季的特殊格式
    
    2026赛季格式：
    - 东区第1轮~东区第18轮 → 1001-1018
    - 西区第1轮~西区第18轮 → 2001-2018
    - 附加赛（决赛、3-4名等）→ 3000+
    """
    if not round_str:
        return None
    
    round_str = str(round_str).strip()
    
    # 2026赛季特殊处理
    if season == '2026':
        # 东区
        match = re.search(r'东区第(\d+)轮', round_str)
        if match:
            return 1000 + int(match.group(1))
        
        # 西区
        match = re.search(r'西区第(\d+)轮', round_str)
        if match:
            return 2000 + int(match.group(1))
        
        # 附加赛：决赛第1回合→3001, 决赛第2回合→3002
        # 3-4名第1回合→3011, 3-4名第2回合→3012
        # 5-6名第1回合→3021, 5-6名第2回合→3022
        # ...
        match = re.search(r'(\S+)第(\d+)回合', round_str)
        if match:
            playoff_type = match.group(1)
            leg = int(match.group(2))
            # 映射附加赛类型
            playoff_map = {
                '决赛': 30,
                '3-4名': 31,
                '5-6名': 32,
                '7-8名': 33,
                '9-10名': 34,
                '11-12名': 35,
                '13-14名': 36,
                '15-16名': 37,
                '17-18名': 38,
                '19-20名': 39,
            }
            base = playoff_map.get(playoff_type, 30)
            return 3000 + base * 10 + leg
        
        # 回退到普通提取
        match = re.search(r'\d+', round_str)
        return int(match.group()) if match else None
    else:
        # 普通赛季
        match = re.search(r'\d+', round_str)
        return int(match.group()) if match else None

def parse_score(score_str):
    """解析比分字符串"""
    if not score_str or pd.isna(score_str) or score_str == '待采集':
        return None, None
    try:
        parts = str(score_str).split('-')
        if len(parts) == 2:
            return int(parts[0]), int(parts[1])
    except:
        pass
    return None, None

def clean_and_import():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    print("=" * 70)
    print("清空并重新导入日职J1数据")
    print("=" * 70)
    
    # 1. 清空所有J1相关数据
    print("\n【1. 清空J1相关数据】")
    tables_to_clean = [
        'history_j1',
        'league_season',  # 只清空J1的
        'team_season_stats',
        'team_elo_round',
        'team_elo_current',
        'team_elo_log',
    ]
    
    for table in tables_to_clean:
        try:
            if table == 'league_season':
                c.execute("DELETE FROM league_season WHERE league_code='J1'")
            elif table == 'team_elo_round':
                c.execute("DELETE FROM team_elo_round WHERE league_code='J1'")
            elif table == 'team_season_stats':
                c.execute("DELETE FROM team_season_stats WHERE league_code='J1'")
            elif table == 'team_elo_current':
                c.execute("DELETE FROM team_elo_current WHERE league_code='J1'")
            elif table == 'team_elo_log':
                c.execute("DELETE FROM team_elo_log WHERE league_code='J1'")
            else:
                c.execute(f"DELETE FROM {table}")
            print(f"   {table}: 清空 {c.rowcount} 条")
        except Exception as e:
            print(f"   {table}: 跳过 ({e})")
    
    conn.commit()
    
    # 2. 读取Excel
    print("\n【2. 读取Excel】")
    df = pd.read_excel(EXCEL_PATH)
    print(f"   总记录数: {len(df)}")
    
    # 查看列名
    print(f"   列名: {list(df.columns)}")
    
    # 3. 导入比赛数据
    print("\n【3. 导入比赛数据】")
    inserted = 0
    seasons_added = set()
    
    for _, row in df.iterrows():
        season = str(row['赛季']).strip()
        
        # 跳过 2026-2027 赛季
        if season == '2026-2027':
            continue
        
        round_num = extract_round_number(str(row['轮次']), season)
        round_name = str(row['轮次']).strip()
        
        # 处理日期时间
        match_date_raw = row['比赛日期']
        if pd.notna(match_date_raw):
            if isinstance(match_date_raw, str):
                match_date = match_date_raw.split(' ')[0]
            else:
                match_date = str(match_date_raw).split(' ')[0]
        else:
            match_date = None
        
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
            
            # 添加赛季配置
            if season not in seasons_added:
                seasons_added.add(season)
                c.execute('''
                    INSERT INTO league_season (league_code, league_name, season, is_current, is_active)
                    VALUES (?, ?, ?, ?, ?)
                ''', ('J1', '日职', season, 1 if season == '2026' else 0, 1))
    
    conn.commit()
    print(f"   插入 {inserted} 条比赛记录")
    print(f"   添加 {len(seasons_added)} 个赛季配置")
    
    # 4. 计算积分榜
    print("\n【4. 计算积分榜】")
    calculate_standings(conn)
    
    # 5. 计算Elo
    print("\n【5. 计算Elo】")
    calculate_elo(conn)
    
    # 6. 验证
    print("\n【6. 验证结果】")
    c.execute("SELECT season, COUNT(*) FROM history_j1 GROUP BY season ORDER BY season")
    for r in c.fetchall():
        print(f"   {r[0]}赛季: {r[1]}场")
    
    conn.close()
    print("\n" + "=" * 70)
    print("日职J1数据导入完成！")
    print("=" * 70)

def calculate_standings(conn):
    """计算积分榜"""
    c = conn.cursor()
    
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
    
    total = 0
    for season, matches in sorted(seasons_data.items()):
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
                
                for team in [home, away]:
                    if team not in team_stats:
                        team_stats[team] = {'played': 0, 'wins': 0, 'draws': 0, 'losses': 0,
                                          'gf': 0, 'ga': 0, 'points': 0}
                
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
            
            sorted_teams = sorted(team_stats.items(), 
                                 key=lambda x: (-x[1]['points'], -(x[1]['gf'] - x[1]['ga']), -x[1]['gf']))
            
            for pos, (team, stats) in enumerate(sorted_teams, 1):
                c.execute('''
                    INSERT INTO team_season_stats (
                        league_code, season, round_number, position, team_name,
                        played, wins, draws, losses, goals_for, goals_against, goal_diff, points
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', ('J1', season, round_num, pos, team,
                      stats['played'], stats['wins'], stats['draws'], stats['losses'],
                      stats['gf'], stats['ga'], stats['gf'] - stats['ga'], stats['points']))
                total += 1
    
    conn.commit()
    print(f"   插入 {total} 条积分榜记录")

def calculate_elo(conn):
    """计算Elo"""
    c = conn.cursor()
    
    INITIAL_ELO = 1500.0
    K_FACTOR = 32.0
    HOME_ADVANTAGE = 50.0
    REGRESSION_FACTOR = 0.90
    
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
    
    total = 0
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
            
            match_date = round_matches[round_num][0][2]
            for team, elo in team_elo.items():
                c.execute('''
                    INSERT INTO team_elo_round (league_code, season, round_number, team_name, elo, match_date)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', ('J1', season, round_num, team, round(elo, 1), match_date))
                total += 1
    
    conn.commit()
    print(f"   插入 {total} 条Elo记录")

if __name__ == '__main__':
    clean_and_import()
