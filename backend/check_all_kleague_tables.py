# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== 检查所有表中的K联赛数据 ===')

# 列出所有表
c.execute('SELECT name FROM sqlite_master WHERE type="table"')
tables = [row[0] for row in c.fetchall()]
print(f'数据库中的表: {tables}')

print()
for t in tables:
    try:
        # 获取表结构
        c.execute(f'PRAGMA table_info({t})')
        cols = [col[1] for col in c.fetchall()]
        
        # 检查是否有league_code或类似字段
        if 'league_code' in cols or 'league' in str(cols).lower():
            c.execute(f'SELECT COUNT(*) FROM {t}')
            total = c.fetchone()[0]
            
            # 检查K联赛数据
            if 'league_code' in cols:
                c.execute(f'SELECT COUNT(*) FROM {t} WHERE league_code IN ("K1", "KLEAGUE")')
                k_count = c.fetchone()[0]
            else:
                k_count = 0
            
            if k_count > 0:
                print(f'{t}: 总计{total}条, K联赛{k_count}条')
        elif 'home_team' in cols or 'team_name' in cols:
            c.execute(f'SELECT COUNT(*) FROM {t}')
            cnt = c.fetchone()[0]
            print(f'{t}: {cnt}条 (有球队字段)')
    except Exception as e:
        print(f'{t}: 检查失败 - {e}')

conn.close()
