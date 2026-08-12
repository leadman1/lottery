# -*- coding: utf-8 -*-
"""
为TeamSeasonStats添加round_number字段，支持每轮积分榜
"""
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 检查是否已有round_number字段
cursor.execute("PRAGMA table_info(team_season_stats)")
columns = [col[1] for col in cursor.fetchall()]
print(f"当前team_season_stats表字段: {columns}")

if 'round_number' not in columns:
    print("添加round_number字段...")
    # 删除旧的唯一约束
    cursor.execute("DROP INDEX IF EXISTS uq_team_season")
    # 添加新字段
    cursor.execute("ALTER TABLE team_season_stats ADD COLUMN round_number INTEGER DEFAULT 0")
    # 创建新的唯一约束
    cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_team_season_round ON team_season_stats(league_code, season, team_name, round_number)")
    conn.commit()
    print("字段添加成功!")
else:
    print("round_number字段已存在")

# 检查新结构
cursor.execute("PRAGMA table_info(team_season_stats)")
columns = [col[1] for col in cursor.fetchall()]
print(f"更新后team_season_stats表字段: {columns}")

conn.close()
