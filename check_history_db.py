import sqlite3
import os

# 找到K联赛数据库
db_dir = 'database'
for folder in os.listdir(db_dir):
    if 'K' in folder:
        folder_path = os.path.join(db_dir, folder)
        for f in os.listdir(folder_path):
            if f.endswith('.db'):
                db_path = os.path.join(folder_path, f)
                print(f'找到数据库: {db_path}')
                
                conn = sqlite3.connect(db_path)
                c = conn.cursor()
                
                # 查看表
                c.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = c.fetchall()
                print(f'表: {[t[0] for t in tables]}')
                
                # 查看matches表结构
                c.execute('PRAGMA table_info(matches)')
                cols = c.fetchall()
                print('matches表字段:')
                for col in cols:
                    print(f'  {col[1]} ({col[2]})')
                
                # 查看示例数据（有比分和赔率）
                c.execute("SELECT match_date, home_team, away_team, score_home, score_away, odd_home, odd_draw, odd_away FROM matches WHERE score_home IS NOT NULL AND odd_home IS NOT NULL LIMIT 3")
                rows = c.fetchall()
                print('\n示例数据:')
                for row in rows:
                    print(f'  {row}')
                
                conn.close()
                break
