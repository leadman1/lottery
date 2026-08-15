# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== 清空K1相关数据 ===')

# 清空 history_kleague
c.execute('DELETE FROM history_kleague WHERE league_code="K1"')
print(f'history_kleague 删除: {c.rowcount}')

# 清空 league_match
c.execute('DELETE FROM league_match WHERE league_code="K1"')
print(f'league_match 删除: {c.rowcount}')

# 清空 league_season
c.execute('DELETE FROM league_season WHERE league_code="K1"')
print(f'league_season 删除: {c.rowcount}')

# 清空 team_elo_round
c.execute('DELETE FROM team_elo_round WHERE league_code="K1"')
print(f'team_elo_round 删除: {c.rowcount}')

# 清空 team_season_stats
c.execute('DELETE FROM team_season_stats WHERE league_code="K1"')
print(f'team_season_stats 删除: {c.rowcount}')

conn.commit()
conn.close()

print('\nK1数据已清空！')

