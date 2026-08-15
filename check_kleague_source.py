# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

# 检查K联赛原始数据库
print('=== 检查K联赛原始数据库 (database/K联赛/kleague.db) ===')
try:
    conn = sqlite3.connect('database/K联赛/kleague.db')
    c = conn.cursor()
    c.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [r[0] for r in c.fetchall()]
    print(f'表数量: {len(tables)}')
    for t in tables:
        c.execute(f'SELECT COUNT(*) FROM "{t}"')
        count = c.fetchone()[0]
        print(f'  {t}: {count}条')
    conn.close()
except Exception as e:
    print(f'错误: {e}')

print()

# 检查history.db
print('=== 检查K联赛历史数据库 (database/K联赛/history.db) ===')
try:
    conn = sqlite3.connect('database/K联赛/history.db')
    c = conn.cursor()
    c.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [r[0] for r in c.fetchall()]
    print(f'表数量: {len(tables)}')
    for t in tables:
        c.execute(f'SELECT COUNT(*) FROM "{t}"')
        count = c.fetchone()[0]
        print(f'  {t}: {count}条')
    
    # 检查是否有赔率相关字段
    print()
    print('赔率相关字段:')
    for t in tables:
        c.execute(f'PRAGMA table_info("{t}")')
        cols = [r[1] for r in c.fetchall()]
        odds_cols = [c for c in cols if any(k in c.lower() for k in ['odds', 'hdcp', 'handicap', 'yapan', 'asia', 'euro', 'win', '赔'])]
        if odds_cols:
            print(f'  ★ {t}: {odds_cols}')
    
    # 检查一个示例数据
    print()
    print('=== yapan_odds表示例 ===')
    c.execute("SELECT * FROM yapan_odds LIMIT 1")
    cols = [d[0] for d in c.description]
    print(f'字段: {cols}')
    c.execute("SELECT * FROM yapan_odds LIMIT 3")
    for row in c.fetchall():
        print(row)
    
    conn.close()
except Exception as e:
    print(f'错误: {e}')

print()

# 检查okooo.db
print('=== 检查okooo数据库 ===')
try:
    conn = sqlite3.connect('backend/okooo.db')
    c = conn.cursor()
    c.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [r[0] for r in c.fetchall()]
    print(f'表数量: {len(tables)}')
    for t in tables:
        c.execute(f'SELECT COUNT(*) FROM "{t}"')
        count = c.fetchone()[0]
        print(f'  {t}: {count}条')
    
    # 检查赔率字段
    print()
    print('赔率相关字段:')
    for t in tables:
        c.execute(f'PRAGMA table_info("{t}")')
        cols = [d[1] for d in c.fetchall()]
        odds_cols = [c for c in cols if any(k in c.lower() for k in ['odds', 'hdcp', 'handicap', 'yapan', 'asia', 'euro', '赔', '胜', '平', '负'])]
        if odds_cols:
            print(f'  ★ {t}: {odds_cols}')
    
    conn.close()
except Exception as e:
    print(f'错误: {e}')
