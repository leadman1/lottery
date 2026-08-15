# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

print('=' * 60)
print('数据对比分析')
print('=' * 60)

# 1. 主数据库
print('\n【1. 主数据库 backend/football_prediction_v2.db】')
conn = sqlite3.connect('backend/football_prediction_v2.db')
c = conn.cursor()
c.execute("PRAGMA table_info(history_kleague)")
cols = [col[1] for col in c.fetchall()]
print(f'字段数: {len(cols)}')
print(f'字段: {cols}')
c.execute("SELECT COUNT(*) FROM history_kleague")
print(f'比赛数: {c.fetchone()[0]}')
conn.close()

# 2. K联赛原始数据库
print('\n【2. K联赛原始数据库 database/K联赛/kleague.db】')
conn = sqlite3.connect('database/K联赛/kleague.db')
c = conn.cursor()
c.execute("PRAGMA table_info(matches)")
cols = [col[1] for col in c.fetchall()]
print(f'字段数: {len(cols)}')
odds_cols = [c for c in cols if any(k in c.lower() for k in ['odds', 'hdcp', 'handicap', 'elo', 'win'])]
print(f'赔率/ELO相关字段: {odds_cols}')
c.execute("SELECT COUNT(*) FROM matches")
print(f'比赛数: {c.fetchone()[0]}')

# 检查odds表
c.execute("SELECT COUNT(*) FROM odds")
print(f'赔率数据数: {c.fetchone()[0]}')

# odds表结构
print('\nodds表结构:')
c.execute("PRAGMA table_info(odds)")
for col in c.fetchall():
    print(f'  {col[1]}: {col[2]}')
conn.close()

# 3. K联赛历史数据库
print('\n【3. K联赛历史数据库 database/K联赛/history.db】')
conn = sqlite3.connect('database/K联赛/history.db')
c = conn.cursor()
c.execute("PRAGMA table_info(matches)")
cols = [col[1] for col in c.fetchall()]
print(f'字段数: {len(cols)}')
print(f'字段: {cols}')
c.execute("SELECT COUNT(*) FROM matches")
print(f'比赛数: {c.fetchone()[0]}')

# 检查有赔率数据的比赛
c.execute("SELECT COUNT(*) FROM matches WHERE ah_handicap IS NOT NULL")
print(f'有亚盘数据: {c.fetchone()[0]}')
conn.close()

# 4. 结论
print('\n' + '=' * 60)
print('结论')
print('=' * 60)
print('''
现有数据情况：
  主数据库 (football_prediction_v2.db):
    - history_kleague: 只有基础信息（日期、比分、ELO）
    - ❌ 没有亚盘、欧赔数据
    
  原始数据源:
    - kleague.db: 有 odds 表（欧赔、亚盘、大小球的终赔数据）
    - history.db: matches表有 ah_handicap, ah_home_odds, ah_away_odds, odd_home等字段

缺失数据：
  ❌ 亚盘初盘/终盘
  ❌ 欧赔初赔/终赔
  ❌ 大小球初盘/终盘
  ❌ 赔率变化趋势

需要做：
  1. 从原始数据源（kleague.db 或 history.db）提取赔率数据
  2. 迁移到主数据库的 history_kleague 表
  3. 扩展表结构增加赔率字段
''')
