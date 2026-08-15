# -*- coding: utf-8 -*-
"""
手动更新G2 Elo当前值
"""
import sqlite3
import os
import sys
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print('更新G2 Elo当前值:')
print('=' * 60)

# 获取2026赛季最后轮次的Elo
c.execute('''
    SELECT t.team_name, t.elo, t.season, t.round_number
    FROM team_elo_round t
    INNER JOIN (
        SELECT team_name, MAX(season || '-' || round_number) as max_season_round
        FROM team_elo_round
        WHERE league_code='G2'
        GROUP BY team_name
    ) latest ON t.team_name = latest.team_name 
        AND (t.season || '-' || t.round_number) = latest.max_season_round
    WHERE t.league_code = 'G2'
''')
g2_teams = c.fetchall()
print(f'球队数: {len(g2_teams)}')

# 清空旧数据
c.execute('DELETE FROM team_elo_current WHERE league_code="G2"')
print(f'删除旧数据: {c.rowcount}条')

# 插入新数据
now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
inserted = 0
for team_name, elo, season, round_number in g2_teams:
    c.execute('''
        INSERT INTO team_elo_current (team_name, league_code, league_name, elo_rating, elo_initial, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (team_name, 'G2', '德乙', round(elo, 2), 1500.0, now, now))
    inserted += 1

conn.commit()
print(f'插入新数据: {inserted}条')

# 验证
print()
print('G2 Elo排行前5:')
c.execute('SELECT team_name, elo_rating FROM team_elo_current WHERE league_code="G2" ORDER BY elo_rating DESC LIMIT 5')
for r in c.fetchall():
    print(f'  {r[0]}: {r[1]}')

conn.close()
print()
print('完成！')
