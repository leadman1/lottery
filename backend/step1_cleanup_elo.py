# -*- coding: utf-8 -*-
"""
任务1: 精简ELO表
- 删除冗余的 ELO 表
- 只保留 team_elo_current 和 team_elo_history
"""

import sqlite3
import os

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(PROJECT_ROOT, 'football_prediction_v2.db')

# 需要删除的冗余表
TABLES_TO_DELETE = [
    'team_elo_log',           # ELO变化日志 - 可从 current/history 推导
    'team_elo_round',         # 每轮ELO快照 - 数据量大，可按需重新计算
    'team_elo_season_transition',  # 赛季过渡 - 可从 history 推导
]

def main():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    print('=' * 60)
    print('任务1: 精简ELO表')
    print('=' * 60)
    
    # 获取所有表
    c.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [t[0] for t in c.fetchall()]
    
    # 检查需要保留的表是否存在
    print('\n当前ELO相关表:')
    elo_tables = [t for t in tables if 'elo' in t.lower()]
    for t in elo_tables:
        c.execute(f'SELECT COUNT(*) FROM {t}')
        count = c.fetchone()[0]
        print(f'  {t}: {count} 条')
    
    # 删除冗余表
    print('\n删除冗余表:')
    for table_name in TABLES_TO_DELETE:
        if table_name in tables:
            c.execute(f'DROP TABLE IF EXISTS {table_name}')
            print(f'  Delete: {table_name} [OK]')
        else:
            print(f'  跳过: {table_name} (不存在)')
    
    conn.commit()
    conn.close()
    
    print('\n[OK] ELO表精简完成!')
    
    # 验证
    print('\n精简后的ELO表:')
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [t[0] for t in c.fetchall()]
    elo_tables = [t for t in tables if 'elo' in t.lower()]
    for t in elo_tables:
        c.execute(f'SELECT COUNT(*) FROM {t}')
        count = c.fetchone()[0]
        print(f'  {t}: {count} 条')
    conn.close()

if __name__ == '__main__':
    main()

