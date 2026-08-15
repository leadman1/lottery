# -*- coding: utf-8 -*-
"""
完全清空G2相关数据
"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('完全清空G2相关数据...')

# 1. 清空历史表
c.execute('DELETE FROM history_g2')
print(f'history_g2: {c.rowcount}条')

# 2. 清空league_season
c.execute('DELETE FROM league_season WHERE league_code="G2"')
print(f'league_season G2: {c.rowcount}条')

# 3. 清空team_season_stats
c.execute('DELETE FROM team_season_stats WHERE league_code="G2"')
print(f'team_season_stats G2: {c.rowcount}条')

# 4. 清空team_elo_round
c.execute('DELETE FROM team_elo_round WHERE league_code="G2"')
print(f'team_elo_round G2: {c.rowcount}条')

# 5. 清空team_elo_current
c.execute('DELETE FROM team_elo_current WHERE league_code="G2"')
print(f'team_elo_current G2: {c.rowcount}条')

conn.commit()
conn.close()
print()
print('完成！')
