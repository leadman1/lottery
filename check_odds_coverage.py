# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

print('=== 1. 检查 kleague.db odds 表的数据 ===')
conn = sqlite3.connect('database/K联赛/kleague.db')
c = conn.cursor()
c.execute("SELECT COUNT(*) FROM odds")
print(f'总赔率记录: {c.fetchone()[0]}条')

# 检查亚盘数据
c.execute("SELECT COUNT(*) FROM odds WHERE handicap_line IS NOT NULL")
print(f'有亚盘数据的: {c.fetchone()[0]}条')

# 检查大小球数据
c.execute("SELECT COUNT(*) FROM odds WHERE over_line IS NOT NULL")
print(f'有大小球数据的: {c.fetchone()[0]}条')

# 示例亚盘数据
print()
print('亚盘示例数据:')
c.execute("SELECT * FROM odds WHERE handicap_line IS NOT NULL LIMIT 2")
cols = [d[0] for d in c.description]
cols_filtered = [c for c in cols if c.startswith("handicap") or c.startswith("over") or c.startswith("under")]
print(f'字段: {cols_filtered}')
for row in c.fetchall():
    print(f'  match_id={row[1]}, handicap_line={row[8]}, home={row[7]}, away={row[9]}, over_line={row[10]}, over={row[9]}, under={row[12]}')

conn.close()

print()
print('=== 2. 检查 history.db matches 表的赔率字段 ===')
conn = sqlite3.connect('database/K联赛/history.db')
c = conn.cursor()
c.execute("PRAGMA table_info(matches)")
cols = [col[1] for col in c.fetchall()]
odds_cols = [c for c in cols if any(k in c.lower() for k in ['odds', 'hdcp', 'handicap', 'ah_', 'ou_', 'yapan', 'euro', '赔', 'win'])]
print(f'赔率相关字段: {odds_cols}')

# 检查有赔率数据的比赛数
if 'ah_handicap' in cols:
    c.execute("SELECT COUNT(*) FROM matches WHERE ah_handicap IS NOT NULL")
    print(f'有亚盘数据的比赛: {c.fetchone()[0]}条 / 3809条')

# 示例数据
c.execute("SELECT * FROM matches WHERE ah_handicap IS NOT NULL LIMIT 1")
if c.description:
    cols = [d[0] for d in c.description]
    row = c.fetchone()
    if row:
        print()
        print('示例数据:')
        for i, col in enumerate(cols):
            if row[i] is not None and row[i] != '':
                print(f'  {col}: {row[i]}')

conn.close()

print()
print('=== 3. 现有赔率数据总结 ===')
print('kleague.db odds表:')
print('  - 欧赔: home_win, draw, away_win')
print('  - 亚盘: handicap_line(盘口), handicap_home(主队赔率), handicap_away(客队赔率)')
print('  - 大小: over_line(盘口), over_odds, under_odds')
print()
print('history.db matches表:')
print('  - 亚盘: ah_handicap, ah_home_odds, ah_away_odds')
print()
print('缺失数据:')
print('  ❌ 欧赔初赔/终赔')
print('  ❌ 亚盘初盘/终盘变化')
print('  ❌ 大小球初盘/终盘')
print('  ❌ 赔率变化趋势')
