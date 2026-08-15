# -*- coding: utf-8 -*-
"""
任务3: 清理空记录（修复版）
- 只删除比分字段为NULL的记录
- 保留0:0这样的有效比分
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
    print('Task 3: Clean Empty Records (Fixed)')
    print('=' * 60)
    
    total_before = 0
    total_after = 0
    total_deleted = 0
    
    for table_name in HISTORY_TABLES:
        c.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table_name}'")
        if not c.fetchone():
            continue
        
        c.execute(f'SELECT COUNT(*) FROM {table_name}')
        count_before = c.fetchone()[0]
        total_before += count_before
        
        # 只删除比分字段为NULL的记录（0:0是有效比分）
        c.execute(f"DELETE FROM {table_name} WHERE home_score IS NULL OR away_score IS NULL")
        deleted_scores = c.rowcount
        
        # 删除既没有主队也没有客队的记录
        c.execute(f"DELETE FROM {table_name} WHERE (home_team IS NULL OR TRIM(home_team) = '') AND (away_team IS NULL OR TRIM(away_team) = '')")
        deleted_teams = c.rowcount
        
        total_deleted += deleted_scores + deleted_teams
        
        c.execute(f'SELECT COUNT(*) FROM {table_name}')
        count_after = c.fetchone()[0]
        total_after += count_after
        
        if deleted_scores + deleted_teams > 0:
            print(f'{table_name}: {count_before} -> {count_after} (deleted: {deleted_scores + deleted_teams})')
    
    conn.commit()
    conn.close()
    
    print(f'\n[OK] Summary: {total_before} -> {total_after} (deleted: {total_deleted})')

if __name__ == '__main__':
    main()
