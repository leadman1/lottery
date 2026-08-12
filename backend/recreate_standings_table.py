# -*- coding: utf-8 -*-
"""删除并重建team_season_stats表"""
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 删除旧表
print("删除旧表...")
cursor.execute("DROP TABLE IF EXISTS team_season_stats")
conn.commit()
print("旧表已删除")

conn.close()
print("完成！请重新运行 calculate_standings_by_round.py")
