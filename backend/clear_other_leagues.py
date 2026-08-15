# -*- coding: utf-8 -*-
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('正在清空非K联赛数据...')

# 清空 league_match 表中非K1数据
c.execute("DELETE FROM league_match WHERE league_code != 'K1'")
deleted_matches = c.rowcount
print(f'已删除 league_match: {deleted_matches} 条')

# 清空 team_elo_round 表中非K1数据
c.execute("DELETE FROM team_elo_round WHERE league_code != 'K1'")
deleted_elo = c.rowcount
print(f'已删除 team_elo_round: {deleted_elo} 条')

# 清空 team_season_stats 表中非K1数据
c.execute("DELETE FROM team_season_stats WHERE league_code != 'K1'")
deleted_standings = c.rowcount
print(f'已删除 team_season_stats: {deleted_standings} 条')

conn.commit()
conn.close()

print('\n清空完成！')
print('=' * 40)
print('当前数据库中只剩K1联赛数据')
