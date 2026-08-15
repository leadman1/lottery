# -*- coding: utf-8 -*-
"""排查高赔双选候选为空的问题"""
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 检查今天期次
c.execute("""
    SELECT COUNT(*) 
    FROM matches 
    WHERE period = '260815' AND status = 'SCHEDULED'
""")
print(f'期次260815的比赛数: {c.fetchone()[0]}')

# 检查今天的预测记录
c.execute("""
    SELECT COUNT(*)
    FROM predictions
    WHERE date(created_at) = '2026-08-15'
""")
print(f'今天的预测记录数: {c.fetchone()[0]}')

# 检查260815期比赛的预测记录
c.execute("""
    SELECT COUNT(*)
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    WHERE m.period = '260815'
""")
print(f'260815期的预测记录数: {c.fetchone()[0]}')

# 检查同时满足期次和预测的记录
c.execute("""
    SELECT COUNT(DISTINCT m.id)
    FROM matches m
    JOIN predictions p ON m.id = p.match_id
    WHERE m.period = '260815' AND m.status = 'SCHEDULED'
""")
print(f'期次260815且有预测的比赛数: {c.fetchone()[0]}')

# 检查有预测且有赔率的记录
c.execute("""
    SELECT COUNT(DISTINCT m.id)
    FROM matches m
    JOIN predictions p ON m.id = p.match_id
    JOIN odds o ON m.id = o.match_id
    WHERE m.period = '260815' AND m.status = 'SCHEDULED'
""")
print(f'期次260815、有预测、有赔率的比赛数: {c.fetchone()[0]}')

conn.close()
