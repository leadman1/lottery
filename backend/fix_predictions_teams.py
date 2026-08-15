# -*- coding: utf-8 -*-
"""修复predictions表的球队名称字段"""
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 查找所有需要修复的记录（home_team为空）
c.execute('''
    SELECT p.id, p.match_id, m.home_team_id, m.away_team_id
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    WHERE p.home_team IS NULL OR p.home_team = ""
''')
records = c.fetchall()
print(f'需要修复的记录数: {len(records)}')

# 获取球队名称
c.execute('SELECT id, name FROM teams')
teams = {row[0]: row[1] for row in c.fetchall()}
print(f'球队总数: {len(teams)}')

fixed = 0
for pred_id, match_id, home_team_id, away_team_id in records:
    home_name = teams.get(home_team_id, "")
    away_name = teams.get(away_team_id, "")
    
    if home_name and away_name:
        c.execute('''
            UPDATE predictions 
            SET home_team = ?, away_team = ?
            WHERE id = ?
        ''', (home_name, away_name, pred_id))
        fixed += 1

conn.commit()
print(f'\n已修复 {fixed} 条记录')

# 验证
c.execute('SELECT COUNT(*) FROM predictions WHERE home_team IS NULL OR home_team = ""')
print(f'剩余未修复记录数: {c.fetchone()[0]}')

c.execute('SELECT COUNT(*) FROM predictions WHERE home_team IS NOT NULL AND home_team != ""')
print(f'已修复记录数: {c.fetchone()[0]}')

# 显示前5条修复后的记录
c.execute('''
    SELECT id, home_team, away_team, created_at
    FROM predictions
    WHERE home_team IS NOT NULL AND home_team != ""
    ORDER BY created_at DESC
    LIMIT 5
''')
print('\n修复后的记录示例:')
for row in c.fetchall():
    print('  ID=%d: %s vs %s | %s' % (row[0], row[1], row[2], row[3]))

conn.close()
