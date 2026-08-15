# -*- coding: utf-8 -*-
import sqlite3
import os

# 检查德甲数据库
path = '..\\database\\德甲\\history.db'
if os.path.exists(path):
    conn = sqlite3.connect(path)
    c = conn.cursor()
    
    # 检查表结构
    c.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [r[0] for r in c.fetchall()]
    print('德甲数据库表: {}'.format(tables))
    
    if 'matches' in tables:
        # 检查2026赛季数据
        c.execute('SELECT COUNT(*) FROM matches WHERE season=?', ('2025-2026',))
        print('2025-2026赛季: {}场比赛'.format(c.fetchone()[0]))
        
        c.execute('SELECT COUNT(*) FROM matches WHERE season=?', ('2026',))
        print('2026赛季: {}场比赛'.format(c.fetchone()[0]))
        
        # 查看赛季列表
        c.execute('SELECT DISTINCT season FROM matches ORDER BY season DESC LIMIT 5')
        print('最近赛季: {}'.format([r[0] for r in c.fetchall()]))
        
        # 查看数据样例
        c.execute('SELECT * FROM matches LIMIT 1')
        cols = [desc[0] for desc in c.description]
        print('字段: {}'.format(cols))
        
        # 查看样例数据
        c.execute('SELECT * FROM matches WHERE season=? LIMIT 2', ('2025-2026',))
        for row in c.fetchall():
            print('样例: {}'.format(row))
    
    conn.close()
else:
    print('德甲数据库不存在')
