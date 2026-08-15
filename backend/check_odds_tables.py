# -*- coding: utf-8 -*-
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== 检查数据库中的赔率相关表 ===')
print()

# 列出所有表
c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
tables = [r[0] for r in c.fetchall()]
print('所有表:')
for t in tables:
    if 'odds' in t.lower() or 'hdcp' in t.lower() or 'asia' in t.lower() or 'ou' in t.lower() or 'yapan' in t.lower() or 'euro' in t.lower():
        print(f'  ★ {t}')
    else:
        print(f'    {t}')
print()

# 检查各个赔率表的结构
odds_tables = ['asian_odds', 'euro_odds', 'yapan_odds', 'odds_history', 'match_odds']
for t in odds_tables:
    try:
        c.execute(f"SELECT sql FROM sqlite_master WHERE type='table' AND name='{t}'")
        result = c.fetchone()
        if result:
            print(f'\n【{t}】')
            print(result[0])
    except:
        pass

# 检查history_kleague表的结构（包含赔率数据）
print('\n【history_kleague表结构】')
c.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='history_kleague'")
result = c.fetchone()
if result:
    print(result[0])

# 检查一条K联赛数据的所有字段
print('\n【K联赛数据示例】')
c.execute("SELECT * FROM history_kleague LIMIT 1")
cols = [d[0] for d in c.description]
print(f'字段数: {len(cols)}')
print('字段列表:')
for i, col in enumerate(cols):
    print(f'  {i+1}. {col}')

conn.close()
