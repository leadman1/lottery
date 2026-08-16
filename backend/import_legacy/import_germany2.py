# -*- coding: utf-8 -*-
"""
导入德乙数据 - 优化版
"""
import pandas as pd
import sqlite3
import os
import sys
import re
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8')

EXCEL_PATH = r"c:\Users\Administrator\WorkBuddy\20260524112247\德乙_数据总表_2020-2027.xlsx"
DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

# 联赛代码
LEAGUE_CODE = 'G2'
LEAGUE_NAME = '德乙'

def extract_round_number(round_str):
    """从轮次字符串提取数字"""
    if not round_str:
        return None
    
    round_str = str(round_str).strip()
    
    # 升级附加赛
    match = re.search(r'升级附加赛第(\d+)回合', round_str)
    if match:
        return 3500 + int(match.group(1))
    
    # 降级附加赛
    match = re.search(r'降级附加赛第(\d+)回合', round_str)
    if match:
        return 3600 + int(match.group(1))
    
    # 普通轮次
    match = re.search(r'第(\d+)轮', round_str)
    if match:
        return int(match.group(1))
    
    return None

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

def normalize_season(season_str):
    """标准化赛季格式"""
    if not season_str:
        return None
    match = re.search(r'(\d{4})-(\d{4})', str(season_str))
    if match:
        return match.group(2)
    return str(season_str)

def import_germany2():
    print('=' * 60)
    print(f'导入 {LEAGUE_NAME} 数据')
    print('=' * 60)
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # 1. 清空旧数据
    print('\n【1. 清空旧数据】')
    
    # 创建历史表
    c.execute(f'''
        CREATE TABLE IF NOT EXISTS history_{LEAGUE_CODE.lower()} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            season VARCHAR(20),
            round_number INTEGER,
            round_name VARCHAR(50),
            match_date DATE,
            match_time VARCHAR(10),
            home_team VARCHAR(100),
            away_team VARCHAR(100),
            home_score INTEGER,
            away_score INTEGER,
            status VARCHAR(20),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    for table in ['league_season', 'team_season_stats', 'team_elo_round', 'team_elo_current']:
        try:
            if table == 'league_season':
                c.execute(f"DELETE FROM {table} WHERE league_code=?", (LEAGUE_CODE,))
            else:
                c.execute(f"DELETE FROM {table} WHERE league_code=?", (LEAGUE_CODE,))
            print(f'  {table}: 清空 {c.rowcount} 条')
        except Exception as e:
            print(f'  {table}: 跳过 ({e})')
    
    # 2. 读取Excel
    print('\n【2. 读取Excel】')
    df = pd.read_excel(EXCEL_PATH, sheet_name='德乙总表')
    print(f'  总记录数: {len(df)}')
    
    # 3. 导入比赛数据
    print('\n【3. 导入比赛数据】')
    inserted = 0
    seasons_added = set()
    season_counts = {}
    
    for _, row in df.iterrows():
        season = normalize_season(str(row['赛季']).strip())
        round_num = extract_round_number(str(row['轮次']))
        round_name = str(row['轮次']).strip()
        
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
            c.execute(f'''
                INSERT INTO history_{LEAGUE_CODE.lower()} (
                    season, round_number, round_name, match_date, match_time,
                    home_team, away_team, home_score, away_score, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (season, round_num, round_name, match_date, match_time,
                  home_team, away_team, home_score, away_score, status))
            inserted += 1
            
            if season not in seasons_added:
                seasons_added.add(season)
                season_counts[season] = 0
            season_counts[season] += 1
    
    conn.commit()
    print(f'  插入 {inserted} 条比赛记录')
    
    # 4. 添加赛季配置
    print('\n【4. 添加赛季配置】')
    for season in sorted(seasons_added):
        c.execute('SELECT COUNT(*) FROM league_season WHERE league_code=? AND season=?', (LEAGUE_CODE, season))
        if c.fetchone()[0] == 0:
            c.execute('''
                INSERT INTO league_season (league_code, league_name, season, is_current)
                VALUES (?, ?, ?, ?)
            ''', (LEAGUE_CODE, LEAGUE_NAME, season, 0))
            print(f'  添加赛季: {season}')
    conn.commit()
    
    # 5. 计算积分榜（简化版：只计算最终积分榜）
    print('\n【5. 计算积分榜】')
    calculate_standings_simple(c, conn, LEAGUE_CODE)
    
    # 6. 计算Elo
    print('\n【6. 计算Elo】')
    calculate_elo(c, conn, LEAGUE_CODE)
    
    # 7. 验证结果
    print('\n【7. 验证结果】')
    for season in sorted(season_counts.keys()):
        print(f'  {season}赛季: {season_counts[season]}场')
    
    conn.close()
    
    print('\n' + '=' * 60)
    print(f'{LEAGUE_NAME}数据导入完成！')
    print('=' * 60)

def calculate_standings_simple(c, conn, league_code):
    """简化版：只计算最终积分榜（每赛季最后1条）"""
    c.execute('SELECT DISTINCT season FROM league_season WHERE league_code=? ORDER BY season', (league_code,))
    seasons = [r[0] for r in c.fetchall()]
    
    total = 0
    
    for season in seasons:
        # 获取该赛季所有球队
        c.execute(f'''
            SELECT DISTINCT home_team FROM history_{league_code.lower()}
            WHERE season=? AND home_score IS NOT NULL
            UNION
            SELECT DISTINCT away_team FROM history_{league_code.lower()}
            WHERE season=? AND home_score IS NOT NULL
        ''', (season, season))
        teams = [r[0] for r in c.fetchall()]
        
        # 获取该赛季最大轮次
        c.execute(f'''
            SELECT MAX(round_number) FROM history_{league_code.lower()}
            WHERE season=? AND home_score IS NOT NULL
        ''', (season,))
        max_round = c.fetchone()[0] or 0
        
        for team in teams:
            stats = get_final_stats(c, league_code, season, team)
            if stats:
                c.execute(f'''
                    INSERT INTO team_season_stats (
                        league_code, season, round_number, team_name,
                        played, wins, draws, losses, goals_for, goals_against, points, goal_diff,
                        home_played, home_wins, home_draws, home_losses, home_goals_for, home_goals_against,
                        away_played, away_wins, away_draws, away_losses, away_goals_for, away_goals_against
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (league_code, season, max_round, team,
                      stats['played'], stats['wins'], stats['draws'], stats['losses'],
                      stats['goals_for'], stats['goals_against'], stats['points'], stats['goal_diff'],
                      stats['home_played'], stats['home_wins'], stats['home_draws'], stats['home_losses'],
                      stats['home_goals_for'], stats['home_goals_against'],
                      stats['away_played'], stats['away_wins'], stats['away_draws'], stats['away_losses'],
                      stats['away_goals_for'], stats['away_goals_against']))
                total += 1
    
    conn.commit()
    print(f'  插入 {total} 条积分榜记录')

def get_final_stats(c, league_code, season, team):
    """获取球队赛季最终统计"""
    # 主场统计
    c.execute(f'''
        SELECT COUNT(*), 
               SUM(CASE WHEN home_score > away_score THEN 1 ELSE 0 END),
               SUM(CASE WHEN home_score = away_score THEN 1 ELSE 0 END),
               SUM(CASE WHEN home_score < away_score THEN 1 ELSE 0 END),
               SUM(home_score), SUM(away_score)
        FROM history_{league_code.lower()}
        WHERE season=? AND home_team=? AND home_score IS NOT NULL
    ''', (season, team))
    home_row = c.fetchone()
    home_played, home_wins, home_draws, home_losses, home_goals_for, home_goals_against = home_row
    
    # 客场统计
    c.execute(f'''
        SELECT COUNT(*), 
               SUM(CASE WHEN away_score > home_score THEN 1 ELSE 0 END),
               SUM(CASE WHEN away_score = home_score THEN 1 ELSE 0 END),
               SUM(CASE WHEN away_score < home_score THEN 1 ELSE 0 END),
               SUM(away_score), SUM(home_score)
        FROM history_{league_code.lower()}
        WHERE season=? AND away_team=? AND home_score IS NOT NULL
    ''', (season, team))
    away_row = c.fetchone()
    away_played, away_wins, away_draws, away_losses, away_goals_for, away_goals_against = away_row
    
    played = (home_played or 0) + (away_played or 0)
    if played == 0:
        return None
    
    wins = (home_wins or 0) + (away_wins or 0)
    draws = (home_draws or 0) + (away_draws or 0)
    losses = (home_losses or 0) + (away_losses or 0)
    goals_for = (home_goals_for or 0) + (away_goals_for or 0)
    goals_against = (home_goals_against or 0) + (away_goals_against or 0)
    points = wins * 3 + draws
    goal_diff = goals_for - goals_against
    
    return {
        'played': played, 'wins': wins, 'draws': draws, 'losses': losses,
        'goals_for': goals_for, 'goals_against': goals_against,
        'points': points, 'goal_diff': goal_diff,
        'home_played': home_played or 0, 'home_wins': home_wins or 0,
        'home_draws': home_draws or 0, 'home_losses': home_losses or 0,
        'home_goals_for': home_goals_for or 0, 'home_goals_against': home_goals_against or 0,
        'away_played': away_played or 0, 'away_wins': away_wins or 0,
        'away_draws': away_draws or 0, 'away_losses': away_losses or 0,
        'away_goals_for': away_goals_for or 0, 'away_goals_against': away_goals_against or 0,
    }

def calculate_elo(c, conn, league_code):
    """计算Elo评分"""
    INITIAL_ELO = 1500.0
    K_FACTOR = 32.0
    HOME_ADVANTAGE = 50.0
    REGRESSION_ANCHOR = 1500.0
    REGRESSION_FACTOR = 0.90
    
    c.execute('SELECT DISTINCT season FROM league_season WHERE league_code=? ORDER BY season', (league_code,))
    seasons = [r[0] for r in c.fetchall()]
    
    total_elo = 0
    team_elo = {}
    
    for season in seasons:
        # 赛季回归
        for team in team_elo:
            team_elo[team] = REGRESSION_ANCHOR * (1 - REGRESSION_FACTOR) + team_elo[team] * REGRESSION_FACTOR
        
        # 获取该赛季所有比赛
        c.execute(f'''
            SELECT match_date, round_number, home_team, away_team, home_score, away_score
            FROM history_{league_code.lower()}
            WHERE season=? AND home_score IS NOT NULL
            ORDER BY round_number, match_date
        ''', (season,))
        matches = c.fetchall()
        
        for match_date, round_number, home_team, away_team, home_score, away_score in matches:
            if home_team not in team_elo:
                team_elo[home_team] = INITIAL_ELO
            if away_team not in team_elo:
                team_elo[away_team] = INITIAL_ELO
            
            home_elo = team_elo[home_team]
            away_elo = team_elo[away_team]
            
            expected_home = 1 / (1 + 10 ** ((away_elo - home_elo - HOME_ADVANTAGE) / 400))
            
            if home_score > away_score:
                actual_home = 1
            elif home_score == away_score:
                actual_home = 0.5
            else:
                actual_home = 0
            
            change_home = K_FACTOR * (actual_home - expected_home)
            
            team_elo[home_team] += change_home
            team_elo[away_team] -= change_home
            
            c.execute(f'''
                INSERT INTO team_elo_round (league_code, season, round_number, team_name, elo, match_date)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (league_code, season, round_number, home_team, round(team_elo[home_team], 1), match_date))
            c.execute(f'''
                INSERT INTO team_elo_round (league_code, season, round_number, team_name, elo, match_date)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (league_code, season, round_number, away_team, round(team_elo[away_team], 1), match_date))
            total_elo += 2
    
    conn.commit()
    print(f'  插入 {total_elo} 条Elo记录')
    
    # 更新team_elo_current
    print('\n【7. 更新Elo当前值】')
    c.execute(f'DELETE FROM team_elo_current WHERE league_code=?', (league_code,))
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    for team, elo in team_elo.items():
        c.execute('''
            INSERT INTO team_elo_current (team_name, league_code, league_name, elo_rating, elo_initial, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (team, league_code, LEAGUE_NAME, round(elo, 2), INITIAL_ELO, now, now))
    print(f'  更新 {len(team_elo)} 条Elo当前值')

if __name__ == '__main__':
    import_germany2()
