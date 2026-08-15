# -*- coding: utf-8 -*-
"""
重新设计数据库架构
1. 按联赛分表存储历史数据
2. 整理数据库结构
"""

import sqlite3
import os
import glob

# 路径配置
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
OLD_DB_PATH = os.path.join(PROJECT_ROOT, 'football_prediction_v2.db')
HISTORY_DB_DIR = os.path.join(os.path.dirname(PROJECT_ROOT), 'database')

# 联赛配置 - 统一命名
LEAGUE_CONFIG = {
    'KLEAGUE': {'name': 'K联赛', 'tables': ['history_kleague']},
    'EPL': {'name': '英超', 'tables': ['history_epl']},
    'LALIGA': {'name': '西甲', 'tables': ['history_laliga']},
    'BUNDESLIGA': {'name': '德甲', 'tables': ['history_bundesliga']},
    'SERIEA': {'name': '意甲', 'tables': ['history_seriea']},
    'LIGUE1': {'name': '法甲', 'tables': ['history_ligue1']},
    'LIGUE2': {'name': '法乙', 'tables': ['history_ligue2']},
    'EREDIVISIE': {'name': '荷甲', 'tables': ['history_eredivisie']},
    'EREDIVISIE2': {'name': '荷乙', 'tables': ['history_eredivisie2']},
    'CHAMPIONSHIP': {'name': '英冠', 'tables': ['history_championship']},
    'SCO': {'name': '苏超', 'tables': ['history_sco']},
    'NOR': {'name': '挪超', 'tables': ['history_nor']},
    'SWE': {'name': '瑞超', 'tables': ['history_swe']},
    'PRIMERA': {'name': '葡超', 'tables': ['history_primera']},
    'UCL': {'name': '欧冠', 'tables': ['history_ucl']},
    'UEL': {'name': '欧联', 'tables': ['history_uel']},
    'J1': {'name': 'J联赛', 'tables': ['history_j1']},
    'BUNDESLIGA2': {'name': '德乙', 'tables': ['history_bundesliga2']},
}

# 旧联赛代码映射
OLD_LEAGUE_MAP = {
    'K联赛': 'KLEAGUE',
    'K1': 'KLEAGUE',
    'K2': 'KLEAGUE',
    '英超': 'EPL',
    '英冠': 'CHAMPIONSHIP',
    '西甲': 'LALIGA',
    '德甲': 'BUNDESLIGA',
    '德乙': 'BUNDESLIGA2',
    '意甲': 'SERIEA',
    '法甲': 'LIGUE1',
    '法乙': 'LIGUE2',
    '荷甲': 'EREDIVISIE',
    '荷乙': 'EREDIVISIE2',
    '葡超': 'PRIMERA',
    '苏超': 'SCO',
    '挪超': 'NOR',
    '瑞超': 'SWE',
    '欧冠': 'UCL',
    '欧联': 'UEL',
    'J联赛': 'J1',
    '瑞超历史数据': 'SWE',
}


def create_history_table(conn, table_name):
    """创建历史比赛表"""
    c = conn.cursor()
    c.execute(f'''
        CREATE TABLE IF NOT EXISTS {table_name} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            season VARCHAR(20),
            round_number INTEGER,
            round_name VARCHAR(50),
            match_date DATE,
            match_time TIME,
            home_team VARCHAR(100),
            away_team VARCHAR(100),
            home_score INTEGER,
            away_score INTEGER,
            status VARCHAR(20),
            home_elo_before FLOAT,
            away_elo_before FLOAT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    c.execute(f'CREATE INDEX IF NOT EXISTS idx_{table_name}_date ON {table_name}(match_date)')
    c.execute(f'CREATE INDEX IF NOT EXISTS idx_{table_name}_season ON {table_name}(season)')
    conn.commit()


def get_table_name(db_path):
    """获取数据库中的比赛表名"""
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [t[0] for t in c.fetchall()]
    conn.close()
    for name in ['matches', '历史总表', '历史']:
        if name in tables:
            return name
    return tables[0] if tables else None


def migrate_league_history(league_code, league_name, table_name):
    """迁移单个联赛的历史数据"""
    old_conn = sqlite3.connect(OLD_DB_PATH)
    old_conn.row_factory = sqlite3.Row
    old_c = old_conn.cursor()
    
    # 读取旧数据
    old_c.execute('''
        SELECT * FROM league_history_matches 
        WHERE league_code = ? AND home_score IS NOT NULL
        ORDER BY match_date
    ''', (league_code,))
    
    rows = old_c.fetchall()
    old_conn.close()
    
    if not rows:
        return 0
    
    # 写入新表
    new_conn = sqlite3.connect(OLD_DB_PATH)
    new_c = new_conn.cursor()
    
    count = 0
    for row in rows:
        try:
            new_c.execute(f'''
                INSERT INTO {table_name} 
                (season, round_number, match_date, match_time, home_team, away_team,
                 home_score, away_score, status, home_elo_before, away_elo_before)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                row['season'],
                row['round_number'],
                row['match_date'],
                row['match_time'],
                row['home_team_name'],
                row['away_team_name'],
                row['home_score'],
                row['away_score'],
                row['status'],
                row['home_elo_before'],
                row['away_elo_before'],
            ))
            count += 1
        except Exception as e:
            pass
    
    new_conn.commit()
    new_conn.close()
    
    return count


def main():
    print('=' * 60)
    print('重新设计数据库架构 - 按联赛分表')
    print('=' * 60)
    
    # 1. 创建新的分表
    print('\n[1] 创建联赛历史分表...')
    new_conn = sqlite3.connect(OLD_DB_PATH)
    for league_code, config in LEAGUE_CONFIG.items():
        for table_name in config['tables']:
            create_history_table(new_conn, table_name)
            print(f'    创建表: {table_name}')
    new_conn.close()
    
    # 2. 迁移数据到分表
    print('\n[2] 迁移数据到分表...')
    for league_code, config in LEAGUE_CONFIG.items():
        for table_name in config['tables']:
            count = migrate_league_history(league_code, config['name'], table_name)
            if count > 0:
                print(f'    {config["name"]} ({league_code}): {count} 条')
    
    # 3. 删除旧的统一表
    print('\n[3] 删除旧表...')
    drop_conn = sqlite3.connect(OLD_DB_PATH)
    drop_c = drop_conn.cursor()
    try:
        drop_c.execute('DROP TABLE IF EXISTS league_history_matches')
        drop_conn.commit()
        print('    删除表: league_history_matches')
    except:
        pass
    drop_conn.close()
    
    print('\n[OK] 数据库重构完成!')
    
    # 4. 统计各表数据量
    print('\n[4] 各联赛数据统计:')
    stat_conn = sqlite3.connect(OLD_DB_PATH)
    stat_c = stat_conn.cursor()
    for league_code, config in LEAGUE_CONFIG.items():
        for table_name in config['tables']:
            stat_c.execute(f'SELECT COUNT(*) FROM {table_name}')
            count = stat_c.fetchone()[0]
            if count > 0:
                print(f'    {table_name}: {count} 条')
    stat_conn.close()


if __name__ == '__main__':
    main()
