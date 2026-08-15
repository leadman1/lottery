# -*- coding: utf-8 -*-
"""
重新迁移历史数据（修复版）
"""

import sqlite3
import os
import glob

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
MAIN_DB_PATH = os.path.join(PROJECT_ROOT, 'football_prediction_v2.db')
HISTORY_DB_DIR = os.path.join(os.path.dirname(PROJECT_ROOT), 'database')

LEAGUE_CONFIG = {
    'history_kleague': {'folder': 'K联赛', 'db_file': 'kleague.db'},
    'history_epl': {'folder': '英超', 'db_file': 'history.db'},
    'history_laliga': {'folder': '西甲', 'db_file': 'history.db'},
    'history_bundesliga': {'folder': '德甲', 'db_file': 'history.db'},
    'history_seriea': {'folder': '意甲', 'db_file': 'history.db'},
    'history_ligue1': {'folder': '法甲', 'db_file': 'ligue1.db'},
    'history_ligue2': {'folder': '法乙', 'db_file': 'ligue2.db'},
    'history_eredivisie': {'folder': '荷甲', 'db_file': 'eredivisie.db'},
    'history_championship': {'folder': '英冠', 'db_file': 'history.db'},
    'history_sco': {'folder': '苏超', 'db_file': 'history.db'},
    'history_nor': {'folder': '挪超', 'db_file': 'nor.db'},
    'history_swe': {'folder': '瑞超历史数据', 'db_file': 'swe.db'},
    'history_primera': {'folder': '葡超', 'db_file': 'history.db'},
    'history_ucl': {'folder': '欧冠', 'db_file': 'ucl.db'},
}


def create_history_table(conn, table_name):
    """创建历史比赛表（包含ELO）"""
    c = conn.cursor()
    c.execute(f'DROP TABLE IF EXISTS {table_name}')
    c.execute(f'''
        CREATE TABLE {table_name} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            season VARCHAR(20),
            round_number INTEGER,
            match_date DATE,
            home_team VARCHAR(100),
            home_team_id VARCHAR(50),
            away_team VARCHAR(100),
            away_team_id VARCHAR(50),
            home_score INTEGER,
            away_score INTEGER,
            result VARCHAR(20),
            home_elo_before FLOAT,
            away_elo_before FLOAT,
            home_elo_after FLOAT,
            away_elo_after FLOAT,
            elo_change_home FLOAT,
            elo_change_away FLOAT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    c.execute(f'CREATE INDEX idx_{table_name}_date ON {table_name}(match_date)')
    c.execute(f'CREATE INDEX idx_{table_name}_season ON {table_name}(season)')
    conn.commit()


def get_table_name(db_path):
    try:
        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        c.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [t[0] for t in c.fetchall()]
        conn.close()
        for name in ['matches', '历史总表', '历史']:
            if name in tables:
                return name
        return tables[0] if tables else None
    except:
        return None


def migrate_one_league(table_name, config):
    folder_path = os.path.join(HISTORY_DB_DIR, config['folder'])
    if not os.path.exists(folder_path):
        print(f'    [SKIP] {config["folder"]} - folder not found')
        return 0
    
    db_path = os.path.join(folder_path, config['db_file'])
    if not os.path.exists(db_path):
        print(f'    [SKIP] {config["folder"]} - file not found: {config["db_file"]}')
        return 0
    
    table = get_table_name(db_path)
    if not table:
        print(f'    [SKIP] {config["folder"]} - no valid table')
        return 0
    
    # 连接源数据库
    src_conn = sqlite3.connect(db_path)
    src_conn.row_factory = sqlite3.Row
    src_c = src_conn.cursor()
    
    # 检查表结构
    src_c.execute(f'PRAGMA table_info({table})')
    all_cols = {row[1] for row in src_c.fetchall()}
    
    # 打印字段用于调试
    print(f'    {table}: columns = {all_cols}')
    
    # 选择所有记录
    src_c.execute(f'SELECT * FROM {table}')
    rows = src_c.fetchall()
    src_conn.close()
    
    if not rows:
        return 0
    
    # 写入目标表
    dst_conn = sqlite3.connect(MAIN_DB_PATH)
    dst_c = dst_conn.cursor()
    
    count = 0
    for row in rows:
        try:
            # 获取比分 - 尝试多个可能的列名
            home_score = None
            away_score = None
            
            for col_name in ['home_score', 'score_home', 'h_score', 'homeGoals']:
                if col_name in all_cols and row[col_name] is not None:
                    home_score = row[col_name]
                    break
            
            for col_name in ['away_score', 'score_away', 'a_score', 'awayGoals']:
                if col_name in all_cols and row[col_name] is not None:
                    away_score = row[col_name]
                    break
            
            # 如果没有比分，跳过
            if home_score is None or away_score is None:
                continue
            
            # 获取其他字段
            season = None
            for col_name in ['season', '赛季']:
                if col_name in all_cols:
                    season = row[col_name]
                    break
            
            round_num = None
            for col_name in ['round', 'round_number', '轮次']:
                if col_name in all_cols:
                    round_num = row[col_name]
                    break
            
            match_date = None
            for col_name in ['match_date', 'date', '比赛日期']:
                if col_name in all_cols:
                    match_date = row[col_name]
                    break
            
            home_team = None
            for col_name in ['home_team', 'home', '主队', 'home_team_id']:
                if col_name in all_cols:
                    home_team = row[col_name]
                    if home_team:
                        home_team = str(home_team)
                        break
            
            away_team = None
            for col_name in ['away_team', 'away', '客队', 'away_team_id']:
                if col_name in all_cols:
                    away_team = row[col_name]
                    if away_team:
                        away_team = str(away_team)
                        break
            
            home_team_id = None
            for col_name in ['home_team_id', 'home_id']:
                if col_name in all_cols:
                    home_team_id = row[col_name]
                    if home_team_id:
                        home_team_id = str(home_team_id)
                        break
            
            away_team_id = None
            for col_name in ['away_team_id', 'away_id']:
                if col_name in all_cols:
                    away_team_id = row[col_name]
                    if away_team_id:
                        away_team_id = str(away_team_id)
                        break
            
            # ELO
            home_elo = None
            for col_name in ['home_elo_before', 'home_elo', 'elo_home']:
                if col_name in all_cols and row[col_name] is not None:
                    home_elo = row[col_name]
                    break
            
            away_elo = None
            for col_name in ['away_elo_before', 'away_elo', 'elo_away']:
                if col_name in all_cols and row[col_name] is not None:
                    away_elo = row[col_name]
                    break
            
            # 计算结果
            if home_score > away_score:
                result = 'home'
            elif home_score < away_score:
                result = 'away'
            else:
                result = 'draw'
            
            dst_c.execute(f'''
                INSERT INTO {table_name} 
                (season, round_number, match_date, home_team, home_team_id, away_team, away_team_id,
                 home_score, away_score, result, home_elo_before, away_elo_before)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                season, round_num, match_date, 
                home_team, home_team_id, away_team, away_team_id,
                home_score, away_score, result,
                home_elo, away_elo
            ))
            count += 1
        except Exception as e:
            pass
    
    dst_conn.commit()
    dst_conn.close()
    
    return count


def main():
    print('=' * 60)
    print('Migrate History Data (Fixed)')
    print('=' * 60)
    
    # 创建表
    print('\n[1] Create tables...')
    conn = sqlite3.connect(MAIN_DB_PATH)
    for table_name in LEAGUE_CONFIG.keys():
        create_history_table(conn, table_name)
    conn.close()
    
    # 迁移数据
    print('\n[2] Migrate data...')
    total = 0
    for table_name, config in LEAGUE_CONFIG.items():
        count = migrate_one_league(table_name, config)
        if count > 0:
            print(f'    {config["folder"]}: {count} records')
            total += count
    
    print(f'\n[OK] Total: {total} records')
    
    # 统计
    print('\n[3] Statistics:')
    stat_conn = sqlite3.connect(MAIN_DB_PATH)
    stat_c = stat_conn.cursor()
    grand_total = 0
    for table_name in LEAGUE_CONFIG.keys():
        stat_c.execute(f'SELECT COUNT(*) FROM {table_name}')
        count = stat_c.fetchone()[0]
        if count > 0:
            print(f'    {table_name}: {count}')
            grand_total += count
    print(f'    Total: {grand_total}')
    stat_conn.close()

if __name__ == '__main__':
    main()
