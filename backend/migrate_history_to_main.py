# -*- coding: utf-8 -*-
"""
将历史数据库迁移到主数据库
- 在主数据库中创建 league_history_matches 表
- 将各联赛的历史数据迁移到这个统一表
- 更新历史规律模块代码
"""

import sqlite3
import os
import glob
import sys

# 项目根目录和主数据库路径
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
MAIN_DB_PATH = os.path.join(PROJECT_ROOT, 'football_prediction_v2.db')

# 历史数据库根目录
HISTORY_DB_DIR = os.path.join(os.path.dirname(PROJECT_ROOT), 'database')

# 联赛代码映射 (文件夹名 -> 联赛代码)
LEAGUE_CODE_MAP = {
    'K联赛': 'KLEAGUE',
    'K1': 'KLEAGUE',
    'K2': 'KLEAGUE2',
    '英超': 'EPL',
    'EPL': 'EPL',
    '英冠': 'CHAMPIONSHIP',
    'CHAMPIONSHIP': 'CHAMPIONSHIP',
    '西甲': 'LALIGA',
    'LALIGA': 'LALIGA',
    '德甲': 'BUNDESLIGA',
    'BUNDESLIGA': 'BUNDESLIGA',
    '德乙': 'BUNDESLIGA2',
    'BUNDESLIGA2': 'BUNDESLIGA2',
    '意甲': 'SERIEA',
    'SERIEA': 'SERIEA',
    '法甲': 'LIGUE1',
    'LIGUE1': 'LIGUE1',
    '法乙': 'LIGUE2',
    'LIGUE2': 'LIGUE2',
    '荷甲': 'EREDIVISIE',
    'EREDIVISIE': 'EREDIVISIE',
    '荷乙': 'EREDIVISIE2',
    'EREDIVISIE2': 'EREDIVISIE2',
    '葡超': 'PRIMERA',
    'PRIMERA': 'PRIMERA',
    '苏超': 'SCO',
    'SCO': 'SCO',
    '挪超': 'NOR',
    'NOR': 'NOR',
    '瑞超': 'SWE',
    'SWE': 'SWE',
    '欧冠': 'UCL',
    'UCL': 'UCL',
    '欧联': 'UEL',
    'UEL': 'UEL',
    'J联赛': 'J1',
    'J1': 'J1',
    '中超': 'CSL',
    'CSL': 'CSL',
    '美职': 'MLS',
    'MLS': 'MLS',
    '澳超': 'AUS',
    'AUS': 'AUS',
}


def create_history_table():
    """在主数据库中创建统一的历史比赛表"""
    conn = sqlite3.connect(MAIN_DB_PATH)
    c = conn.cursor()
    
    # 创建统一历史比赛表
    c.execute('''
        CREATE TABLE IF NOT EXISTS league_history_matches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            league_code VARCHAR(20) NOT NULL,
            league_name VARCHAR(100),
            season VARCHAR(20),
            round_number INTEGER,
            round_name VARCHAR(50),
            match_date DATE,
            match_time TIME,
            home_team_id VARCHAR(50),
            home_team_name VARCHAR(100),
            away_team_id VARCHAR(50),
            away_team_name VARCHAR(100),
            home_score INTEGER,
            away_score INTEGER,
            status VARCHAR(20),
            home_elo_before FLOAT,
            away_elo_before FLOAT,
            source_db VARCHAR(200),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 创建索引
    c.execute('CREATE INDEX IF NOT EXISTS idx_history_league ON league_history_matches(league_code)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_history_season ON league_history_matches(season)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_history_date ON league_history_matches(match_date)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_history_team ON league_history_matches(home_team_name, away_team_name)')
    
    conn.commit()
    conn.close()
    print('[OK] 创建 league_history_matches 表成功')


def get_history_db_files():
    """扫描所有历史数据库文件"""
    db_files = []
    
    if not os.path.isdir(HISTORY_DB_DIR):
        print(f'[WARN] 历史数据库目录不存在: {HISTORY_DB_DIR}')
        return db_files
    
    for folder in os.listdir(HISTORY_DB_DIR):
        folder_path = os.path.join(HISTORY_DB_DIR, folder)
        if not os.path.isdir(folder_path):
            continue
        
        # 查找.db文件
        for db_file in glob.glob(os.path.join(folder_path, '*.db')):
            db_files.append({
                'folder': folder,
                'db_path': db_file
            })
    
    return db_files


def get_table_name(db_path):
    """获取数据库中的比赛表名"""
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [t[0] for t in c.fetchall()]
    conn.close()
    
    # 优先使用 matches, 历史总表
    for name in ['matches', '历史总表', '历史']:
        if name in tables:
            return name
    return tables[0] if tables else None


def migrate_one_db(db_info):
    """迁移单个数据库"""
    folder = db_info['folder']
    db_path = db_info['db_path']
    
    league_code = LEAGUE_CODE_MAP.get(folder, folder.upper())
    
    # 获取表名
    table_name = get_table_name(db_path)
    if not table_name:
        print(f'  [SKIP] {folder}: 无有效表')
        return 0
    
    # 读取数据
    src_conn = sqlite3.connect(db_path)
    src_conn.row_factory = sqlite3.Row
    src_c = src_conn.cursor()
    
    # 获取字段
    src_c.execute(f'PRAGMA table_info({table_name})')
    cols = {row[1] for row in src_c.fetchall()}
    
    # 读取数据
    src_c.execute(f'SELECT * FROM {table_name}')
    rows = src_c.fetchall()
    src_conn.close()
    
    if not rows:
        return 0
    
    # 写入主数据库
    dst_conn = sqlite3.connect(MAIN_DB_PATH)
    dst_c = dst_conn.cursor()
    
    count = 0
    for row in rows:
        try:
            # 提取字段
            league_name = row['league'] if 'league' in cols and row['league'] else folder
            season = row['season'] if 'season' in cols else None
            round_num = row['round'] if 'round' in cols else None
            match_date = row['match_date'] if 'match_date' in cols else None
            match_time = row['match_time'] if 'match_time' in cols else None
            home_team = row['home_team_id'] if 'home_team_id' in cols else None
            away_team = row['away_team_id'] if 'away_team_id' in cols else None
            home_score = row['home_score'] if 'home_score' in cols else None
            away_score = row['away_score'] if 'away_score' in cols else None
            status = row['status'] if 'status' in cols else None
            home_elo = row['home_elo_before'] if 'home_elo_before' in cols else None
            away_elo = row['away_elo_before'] if 'away_elo_before' in cols else None
            
            dst_c.execute('''
                INSERT INTO league_history_matches 
                (league_code, league_name, season, round_number, match_date, match_time,
                 home_team_name, away_team_name, home_score, away_score, status,
                 home_elo_before, away_elo_before, source_db)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (league_code, league_name, season, round_num, match_date, match_time,
                  home_team, away_team, home_score, away_score, status,
                  home_elo, away_elo, db_path))
            
            count += 1
        except Exception as e:
            pass
    
    dst_conn.commit()
    dst_conn.close()
    
    return count


def main():
    print('=' * 60)
    print('历史数据库迁移到主数据库')
    print('=' * 60)
    
    # 1. 创建统一表
    print('\n[1] 创建统一历史比赛表...')
    create_history_table()
    
    # 2. 扫描历史数据库
    print('\n[2] 扫描历史数据库...')
    db_files = get_history_db_files()
    print(f'    找到 {len(db_files)} 个数据库文件')
    
    # 3. 迁移数据
    print('\n[3] 开始迁移数据...')
    total = 0
    for db_info in db_files:
        count = migrate_one_db(db_info)
        total += count
        if count > 0:
            print(f'    {db_info["folder"]}: {count} 条记录')
    
    print(f'\n[OK] 迁移完成，共 {total} 条记录')
    
    # 4. 统计各联赛数据量
    print('\n[4] 各联赛数据统计:')
    conn = sqlite3.connect(MAIN_DB_PATH)
    c = conn.cursor()
    c.execute('''
        SELECT league_code, league_name, COUNT(*) as cnt
        FROM league_history_matches
        GROUP BY league_code
        ORDER BY cnt DESC
    ''')
    for row in c.fetchall():
        print(f'    {row[0]} ({row[1]}): {row[2]} 条')
    conn.close()


if __name__ == '__main__':
    main()
