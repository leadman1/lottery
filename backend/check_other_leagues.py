# -*- coding: utf-8 -*-
import sqlite3
import os

# 检查各联赛数据库
db_files = [
    ('英超', '..\\database\\英超\\history.db'),
    ('德甲', '..\\database\\德甲\\history.db'),
    ('意甲', '..\\database\\意甲\\history.db'),
    ('西甲', '..\\database\\西甲\\history.db'),
    ('法乙', '..\\database\\法乙\\history.db'),
    ('挪超', '..\\database\\挪超\\nor.db'),
    ('荷甲', '..\\database\\荷甲\\history.db'),
    ('K联赛', '..\\database\\K联赛\\kleague.db'),
]

for name, path in db_files:
    if os.path.exists(path):
        try:
            conn = sqlite3.connect(path)
            c = conn.cursor()
            # 检查表结构
            c.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [r[0] for r in c.fetchall()]
            
            # 检查比赛数据
            cnt = 0
            if 'matches' in tables:
                c.execute('SELECT COUNT(*) FROM matches')
                cnt = c.fetchone()[0]
            elif 'history' in tables:
                c.execute('SELECT COUNT(*) FROM history')
                cnt = c.fetchone()[0]
            
            print('{}: {}张表, {}场比赛'.format(name, len(tables), cnt))
            
            # 检查列结构
            if 'matches' in tables:
                c.execute('PRAGMA table_info(matches)')
                cols = [r[1] for r in c.fetchall()]
                print('  matches列: {}'.format(cols[:8]))
            elif 'history' in tables:
                c.execute('PRAGMA table_info(history)')
                cols = [r[1] for r in c.fetchall()]
                print('  history列: {}'.format(cols[:8]))
            
            conn.close()
        except Exception as e:
            print('{}: 错误 - {}'.format(name, e))
    else:
        print('{}: 文件不存在'.format(name))
