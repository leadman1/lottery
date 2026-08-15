# -*- coding: utf-8 -*-
"""
重新设计历史表结构 - 包含 ELO 评分
每个联赛的分表包含该联赛的历史比赛和 ELO 评分
"""

import sqlite3
import os
import glob

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
MAIN_DB_PATH = os.path.join(PROJECT_ROOT, 'football_prediction_v2.db')
HISTORY_DB_DIR = os.path.join(os.path.dirname(PROJECT_ROOT), 'database')

# 联赛配置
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
    'history_uel': {'folder': '欧联', 'db_file': 'uel.db'},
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
    c.execute(f'CREATE INDEX idx_{table_name}_team ON {table_name}(home_team, away_team)')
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


def get_column_map(conn, table_name):
    c = conn.cursor()
    c.execute(f'PRAGMA table_info({table_name})')
    cols = {row[1] for row in c.fetchall()}
    
    return {
        'season': next((c for c in ['season', '赛季'] if c in cols), None),
        'round': next((c for c in ['round', '轮次'] if c in cols), None),
        'date': next((c for c in ['match_date', 'date'] if c in cols), None),
        'home_team': next((c for c in ['home_team', 'home'] if c in cols), None),
        'home_team_id': next((c for c in ['home_team_id'] if c in cols), None),
        'away_team': next((c for c in ['away_team', 'away'] if c in cols), None),
        'away_team_id': next((c for c in ['away_team_id'] if c in cols), None),
        'home_score': next((c for c in ['home_score', 'score_home', '主队得分'] if c in cols), None),
        'away_score': next((c for c in ['away_score', 'score_away', '客队得分'] if c in cols), None),
        'home_elo': next((c for c in ['home_elo_before', 'elo_home'] if c in cols), None),
        'away_elo': next((c for c in ['away_elo_before', 'elo_away'] if c in cols), None),
    }


def migrate_one_league(table_name, config):
    folder_path = os.path.join(HISTORY_DB_DIR, config['folder'])
    if not os.path.exists(folder_path):
        print(f'    [SKIP] 目录不存在: {config["folder"]}')
        return 0
    
    db_path = os.path.join(folder_path, config['db_file'])
    if not os.path.exists(db_path):
        print(f'    [SKIP] 文件不存在: {db_path}')
        return 0
    
    table = get_table_name(db_path)
    if not table:
        return 0
    
    src_conn = sqlite3.connect(db_path)
    src_conn.row_factory = sqlite3.Row
    src_c = src_conn.cursor()
    
    col_map = get_column_map(src_conn, table)
    
    src_c.execute(f'SELECT * FROM {table} ORDER BY match_date')
    rows = src_c.fetchall()
    src_conn.close()
    
    if not rows:
        return 0
    
    dst_conn = sqlite3.connect(MAIN_DB_PATH)
    dst_c = dst_conn.cursor()
    
    count = 0
    for row in rows:
        try:
            home_score = row[col_map['home_score']] if col_map['home_score'] else None
            away_score = row[col_map['away_score']] if col_map['away_score'] else None
            
            if home_score is None or away_score is None:
                continue
            
            # 计算结果
            if home_score > away_score:
                result = 'home'
            elif home_score < away_score:
                result = 'away'
            else:
                result = 'draw'
            
            # ELO变化（简化计算）
            home_elo_before = row[col_map['home_elo']] if col_map['home_elo'] else None
            away_elo_before = row[col_map['away_elo']] if col_map['away_elo'] else None
            
            dst_c.execute(f'''
                INSERT INTO {table_name} 
                (season, round_number, match_date, home_team, home_team_id, away_team, away_team_id,
                 home_score, away_score, result, home_elo_before, away_elo_before,
                 home_elo_after, away_elo_after, elo_change_home, elo_change_away)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                row[col_map['season']] if col_map['season'] else None,
                row[col_map['round']] if col_map['round'] else None,
                row[col_map['date']] if col_map['date'] else None,
                row[col_map['home_team']] if col_map['home_team'] else None,
                row[col_map['home_team_id']] if col_map['home_team_id'] else None,
                row[col_map['away_team']] if col_map['away_team'] else None,
                row[col_map['away_team_id']] if col_map['away_team_id'] else None,
                home_score,
                away_score,
                result,
                home_elo_before,
                away_elo_before,
                None,  # home_elo_after
                None,  # away_elo_after
                None,  # elo_change_home
                None,  # elo_change_away
            ))
            count += 1
        except Exception as e:
            pass
    
    dst_conn.commit()
    dst_conn.close()
    return count


def main():
    print('=' * 60)
    print('重新设计历史表结构 - 包含 ELO')
    print('=' * 60)
    
    # 1. 创建表
    print('\n[1] 创建联赛历史分表（包含ELO）...')
    conn = sqlite3.connect(MAIN_DB_PATH)
    for table_name in LEAGUE_CONFIG.keys():
        create_history_table(conn, table_name)
        print(f'    创建表: {table_name}')
    conn.close()
    
    # 2. 迁移数据
    print('\n[2] 迁移数据...')
    total = 0
    for table_name, config in LEAGUE_CONFIG.items():
        count = migrate_one_league(table_name, config)
        if count > 0:
            print(f'    {config["folder"]}: {count} 条')
            total += count
    
    print(f'\n[OK] 迁移完成，共 {total} 条记录')
    
    # 3. 统计
    print('\n[3] 各联赛数据统计:')
    stat_conn = sqlite3.connect(MAIN_DB_PATH)
    stat_c = stat_conn.cursor()
    total_check = 0
    for table_name, config in LEAGUE_CONFIG.items():
        stat_c.execute(f'SELECT COUNT(*) FROM {table_name}')
        count = stat_c.fetchone()[0]
        if count > 0:
            # 检查有ELO的记录
            stat_c.execute(f'SELECT COUNT(*) FROM {table_name} WHERE home_elo_before IS NOT NULL')
            elo_count = stat_c.fetchone()[0]
            print(f'    {table_name}: {count} 条 (含ELO: {elo_count})')
            total_check += count
    print(f'    总计: {total_check} 条')
    stat_conn.close()


if __name__ == '__main__':
    main()
