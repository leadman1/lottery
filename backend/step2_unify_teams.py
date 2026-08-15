# -*- coding: utf-8 -*-
"""
任务2: 统一球队表
- 建立球队ID与名称的映射关系
- 创建统一的 teams_mapping 表
"""

import sqlite3
import os

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(PROJECT_ROOT, 'football_prediction_v2.db')


def create_teams_mapping_table(conn):
    """创建球队映射表"""
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS teams_mapping (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            team_id VARCHAR(50) UNIQUE,
            team_name VARCHAR(100) NOT NULL,
            team_name_en VARCHAR(100),
            short_name VARCHAR(20),
            country VARCHAR(50),
            league_code VARCHAR(20),
            logo_url VARCHAR(500),
            elo_rating FLOAT DEFAULT 1500,
            source VARCHAR(50),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    c.execute('CREATE INDEX IF NOT EXISTS idx_teams_name ON teams_mapping(team_name)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_teams_league ON teams_mapping(league_code)')
    conn.commit()


def collect_teams_from_sources(conn):
    """从各数据源收集球队"""
    teams = {}
    
    # 1. 从 teams 表收集
    try:
        c = conn.cursor()
        c.execute('SELECT id, name, short_name, country, league FROM teams')
        for row in c.fetchall():
            key = str(row[0])
            if key not in teams:
                teams[key] = {
                    'team_id': key,
                    'team_name': row[1],
                    'short_name': row[2],
                    'country': row[3],
                    'league': row[4],
                    'source': 'teams_table'
                }
    except:
        pass
    
    # 2. 从 team_elo_current 表收集
    try:
        c = conn.cursor()
        c.execute('SELECT team_id, team_name, team_name_en, league_code FROM team_elo_current')
        for row in c.fetchall():
            key = str(row[0]) if row[0] else row[1]
            if key not in teams:
                teams[key] = {
                    'team_id': str(row[0]) if row[0] else row[1],
                    'team_name': row[1],
                    'team_name_en': row[2],
                    'league_code': row[3],
                    'source': 'team_elo_current'
                }
    except:
        pass
    
    # 3. 从历史分表收集球队名
    history_tables = [
        'history_kleague', 'history_epl', 'history_laliga',
        'history_bundesliga', 'history_seriea', 'history_ligue1',
        'history_ligue2', 'history_eredivisie', 'history_championship',
        'history_sco', 'history_nor', 'history_swe', 'history_primera', 'history_ucl'
    ]
    
    for table_name in history_tables:
        try:
            c = conn.cursor()
            # 收集主队
            c.execute(f'SELECT DISTINCT home_team FROM {table_name} WHERE home_team IS NOT NULL')
            for row in c.fetchall():
                key = f'h_{row[0]}'
                if key not in teams and row[0]:
                    teams[key] = {
                        'team_id': row[0],
                        'team_name': row[0],
                        'source': f'{table_name}_home'
                    }
            # 收集客队
            c.execute(f'SELECT DISTINCT away_team FROM {table_name} WHERE away_team IS NOT NULL')
            for row in c.fetchall():
                key = f'a_{row[0]}'
                if key not in teams and row[0]:
                    teams[key] = {
                        'team_id': row[0],
                        'team_name': row[0],
                        'source': f'{table_name}_away'
                    }
        except:
            pass
    
    return teams


def main():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    print('=' * 60)
    print('Task 2: Unify Teams Table')
    print('=' * 60)
    
    # 创建球队映射表
    print('\n[1] Creating teams_mapping table...')
    create_teams_mapping_table(conn)
    
    # 收集球队
    print('\n[2] Collecting teams from all sources...')
    teams = collect_teams_from_sources(conn)
    print(f'    Found {len(teams)} unique teams')
    
    # 去重并插入
    print('\n[3] Inserting teams into mapping table...')
    seen_names = {}  # team_name -> first team_id
    
    for key, team in teams.items():
        team_name = team.get('team_name')
        if not team_name:
            continue
        
        # 如果同名球队已存在，跳过
        if team_name in seen_names:
            continue
        
        seen_names[team_name] = team.get('team_id', team_name)
        
        try:
            c.execute('''
                INSERT OR IGNORE INTO teams_mapping 
                (team_id, team_name, short_name, country, league_code, source)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                team.get('team_id', team_name),
                team_name,
                team.get('short_name'),
                team.get('country'),
                team.get('league_code') or team.get('league'),
                team.get('source', 'unknown')
            ))
        except:
            pass
    
    conn.commit()
    
    # 统计
    c.execute('SELECT COUNT(*) FROM teams_mapping')
    count = c.fetchone()[0]
    print(f'\n[OK] teams_mapping table created with {count} teams')
    
    # 显示样本
    print('\n[4] Sample teams:')
    c.execute('SELECT team_id, team_name, league_code FROM teams_mapping LIMIT 10')
    for row in c.fetchall():
        print(f'    {row[0]}: {row[1]} ({row[2]})')
    
    conn.close()

if __name__ == '__main__':
    main()
