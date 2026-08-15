# -*- coding: utf-8 -*-
"""检查当前期次的比赛和预测情况"""
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 检查当前期次的比赛
c.execute("SELECT COUNT(*) FROM matches WHERE period = '260815' AND status = 'SCHEDULED'")
total = c.fetchone()[0]
print(f'期次260815总比赛数（SCHEDULED）: {total}')

# 检查有预测记录的比赛
c.execute("""
    SELECT COUNT(DISTINCT p.match_id)
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    WHERE m.period = '260815'
""")
with_pred = c.fetchone()[0]
print(f'期次260815有预测记录的比赛数: {with_pred}')

# 检查有预测且有赔率的比赛
c.execute("""
    SELECT COUNT(DISTINCT p.match_id)
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    JOIN odds o ON p.match_id = o.match_id
    WHERE m.period = '260815'
    AND o.home_win IS NOT NULL
""")
with_pred_odds = c.fetchone()[0]
print(f'期次260815有预测且有赔率的比赛数: {with_pred_odds}')

# 显示部分比赛详情
c.execute("""
    SELECT m.id, m.home_team_id, m.away_team_id, t1.name, t2.name
    FROM matches m
    LEFT JOIN teams t1 ON m.home_team_id = t1.id
    LEFT JOIN teams t2 ON m.away_team_id = t2.id
    WHERE m.period = '260815' AND m.status = 'SCHEDULED'
    LIMIT 5
""")
print('\n部分比赛:')
for row in c.fetchall():
    print(f'  ID={row[0]}: {row[3]} vs {row[4]}')

conn.close()
