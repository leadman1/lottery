# -*- coding: utf-8 -*-
"""
任务3: 清理空记录
- 删除没有比分的历史数据
- 清理没有主客队名称的记录
"""

import sqlite3
import os

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(PROJECT_ROOT, 'football_prediction_v2.db')

HISTORY_TABLES = [
    'history_kleague', 'history_epl', 'history_laliga',
    'history_bundesliga', 'history_seriea', 'history_ligue1',
    'history_ligue2', 'history_eredivisie', 'history_championship',
    'history_sco', 'history_nor', 'history_swe', 'history_primera', 'history_ucl'
]


def main():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    print('=' * 60)
    print('Task 3: Clean Empty Records')
    print('=' * 60)
    
    total_before = 0
    total_after = 0
    total_deleted = 0
    
    for table_name in HISTORY_TABLES:
        # 检查表是否存在
        c.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table_name}'")
        if not c.fetchone():
            continue
        
        # 统计清理前
        c.execute(f'SELECT COUNT(*) FROM {table_name}')
        count_before = c.fetchone()[0]
        total_before += count_before
        
        # 删除没有比分的记录
        c.execute(f"DELETE FROM {table_name} WHERE home_score IS NULL OR away_score IS NULL")
        deleted_scores = c.rowcount
        
        # 删除没有主客队名称的记录
        c.execute(f"DELETE FROM {table_name} WHERE (home_team IS NULL OR home_team = '') AND (away_team IS NULL OR away_team = '')")
        deleted_teams = c.rowcount
        
        # 删除比分都为0且没有日期的记录（可能是无效数据）
        c.execute(f"DELETE FROM {table_name} WHERE (home_score = 0 OR home_score IS NULL) AND (away_score = 0 OR away_score IS NULL) AND (match_date IS NULL OR match_date = '')")
        deleted_empty = c.rowcount
        
        total_deleted += deleted_scores + deleted_teams + deleted_empty
        
        # 统计清理后
        c.execute(f'SELECT COUNT(*) FROM {table_name}')
        count_after = c.fetchone()[0]
        total_after += count_after
        
        if deleted_scores + deleted_teams + deleted_empty > 0:
            print(f'{table_name}:')
            print(f'  Before: {count_before} -> After: {count_after}')
            print(f'  Deleted: {deleted_scores + deleted_teams + deleted_empty}')
    
    conn.commit()
    conn.close()
    
    print(f'\n[OK] Cleanup Summary:')
    print(f'  Total before: {total_before}')
    print(f'  Total after: {total_after}')
    print(f'  Deleted: {total_deleted}')

if __name__ == '__main__':
    main()

