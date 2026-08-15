# -*- coding: utf-8 -*-
"""
清空K联赛所有相关数据
"""
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

print('=' * 60)
print('清空K联赛所有数据')
print('=' * 60)

DB_PATH = 'football_prediction_v2.db'
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

# 1. 清空history_kleague
print('\n【1. 清空 history_kleague 表】')
c.execute('SELECT COUNT(*) FROM history_kleague')
before = c.fetchone()[0]
c.execute('DELETE FROM history_kleague')
conn.commit()
print(f'  已删除 {before} 条比赛记录')

# 2. 清空team_elo_round (K联赛)
print('\n【2. 清空 team_elo_round 表 (K联赛)】')
c.execute("DELETE FROM team_elo_round WHERE league_code='K1'")
conn.commit()
print(f'  已删除 {c.rowcount} 条ELO记录')

# 3. 清空team_season_stats (K联赛)
print('\n【3. 清空 team_season_stats 表 (K联赛)】')
c.execute("DELETE FROM team_season_stats WHERE league_code='K1'")
conn.commit()
print(f'  已删除 {c.rowcount} 条积分榜记录')

# 4. 验证
print('\n【4. 验证】')
c.execute('SELECT COUNT(*) FROM history_kleague')
print(f'  history_kleague: {c.fetchone()[0]} 条')

c.execute("SELECT COUNT(*) FROM team_elo_round WHERE league_code='K1'")
print(f'  team_elo_round: {c.fetchone()[0]} 条')

c.execute("SELECT COUNT(*) FROM team_season_stats WHERE league_code='K1'")
print(f'  team_season_stats: {c.fetchone()[0]} 条')

conn.close()
print('\nK联赛数据已全部清空！')
