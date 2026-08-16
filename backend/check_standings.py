# -*- coding: utf-8 -*-
"""检查德甲积分榜数据"""
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 检查德甲积分榜数据
c.execute("SELECT COUNT(*) FROM team_season_stats WHERE league_code='BUNDESLIGA'")
print('德甲team_season_stats记录数:', c.fetchone()[0])

# 检查各赛季德甲积分榜
c.execute("SELECT season, COUNT(DISTINCT round_number) as rounds, COUNT(*) as records FROM team_season_stats WHERE league_code='BUNDESLIGA' GROUP BY season ORDER BY season")
print('\n德甲各赛季积分榜:')
for row in c.fetchall():
    print(f'  {row[0]}: {row[1]}轮, {row[2]}条记录')

# 检查league_match表结构
c.execute("PRAGMA table_info(league_match)")
print('\nleague_match表结构:')
for col in c.fetchall():
    print(f'  {col[1]}: {col[2]}')

# 检查K联赛积分榜数据
c.execute("SELECT COUNT(*) FROM team_season_stats WHERE league_code='KLEAGUE'")
print('\nK联赛team_season_stats记录数:', c.fetchone()[0])

conn.close()
