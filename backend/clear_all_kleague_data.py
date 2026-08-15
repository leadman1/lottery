# -*- coding: utf-8 -*-
"""
清空K联赛所有相关数据（完整版）
"""
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

print('=' * 60)
print('清空K联赛所有数据（完整版）')
print('=' * 60)

DB_PATH = 'football_prediction_v2.db'
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

# 1. history_kleague
print('\n【1. 清空 history_kleague】')
c.execute('SELECT COUNT(*) FROM history_kleague')
print(f'  当前: {c.fetchone()[0]} 条')
c.execute('DELETE FROM history_kleague')
conn.commit()

# 2. league_match
print('\n【2. 清空 league_match (K联赛)】')
c.execute('DELETE FROM league_match WHERE league_code IN ("K1", "KLEAGUE")')
conn.commit()
print(f'  已删除 {c.rowcount} 条')

# 3. league_elo
print('\n【3. 清空 league_elo (K联赛)】')
c.execute('DELETE FROM league_elo WHERE league_code IN ("K1", "KLEAGUE")')
conn.commit()
print(f'  已删除 {c.rowcount} 条')

# 4. league_elo_history
print('\n【4. 清空 league_elo_history (K联赛)】')
c.execute('DELETE FROM league_elo_history WHERE league_code IN ("K1", "KLEAGUE")')
conn.commit()
print(f'  已删除 {c.rowcount} 条')

# 5. league_elo_config
print('\n【5. 清空 league_elo_config (K联赛)】')
c.execute('DELETE FROM league_elo_config WHERE league_code IN ("K1", "KLEAGUE")')
conn.commit()
print(f'  已删除 {c.rowcount} 条')

# 6. team_elo_current
print('\n【6. 清空 team_elo_current (K联赛)】')
c.execute('DELETE FROM team_elo_current WHERE league_code IN ("K1", "KLEAGUE")')
conn.commit()
print(f'  已删除 {c.rowcount} 条')

# 7. team_elo_round
print('\n【7. 清空 team_elo_round (K联赛)】')
c.execute('DELETE FROM team_elo_round WHERE league_code IN ("K1", "KLEAGUE")')
conn.commit()
print(f'  已删除 {c.rowcount} 条')

# 8. team_elo_log
print('\n【8. 清空 team_elo_log (K联赛)】')
c.execute('DELETE FROM team_elo_log WHERE league_code IN ("K1", "KLEAGUE")')
conn.commit()
print(f'  已删除 {c.rowcount} 条')

# 9. team_elo_season_transition
print('\n【9. 清空 team_elo_season_transition (K联赛)】')
c.execute('DELETE FROM team_elo_season_transition WHERE league_code IN ("K1", "KLEAGUE")')
conn.commit()
print(f'  已删除 {c.rowcount} 条')

# 10. league_season
print('\n【10. 清空 league_season (K联赛)】')
c.execute('DELETE FROM league_season WHERE league_code IN ("K1", "KLEAGUE")')
conn.commit()
print(f'  已删除 {c.rowcount} 条')

# 11. league_stats
print('\n【11. 清空 league_stats (K联赛)】')
c.execute('DELETE FROM league_stats WHERE league_code IN ("K1", "KLEAGUE")')
conn.commit()
print(f'  已删除 {c.rowcount} 条')

# 12. teams_mapping
print('\n【12. 清空 teams_mapping (K联赛)】')
c.execute('DELETE FROM teams_mapping WHERE league_code IN ("K1", "KLEAGUE")')
conn.commit()
print(f'  已删除 {c.rowcount} 条')

# 13. teams表 (使用league字段)
print('\n【13. 清空 teams (K联赛)】')
c.execute("DELETE FROM teams WHERE league IN ('K1', 'KLEAGUE', 'K联赛', '韩K联')")
conn.commit()
print(f'  已删除 {c.rowcount} 支球队')

# 14. 清空team_season_stats
print('\n【14. 清空 team_season_stats (K联赛)】')
c.execute("DELETE FROM team_season_stats WHERE league_code IN ('K1', 'KLEAGUE')")
conn.commit()
print(f'  已删除 {c.rowcount} 条')

# 验证
print('\n' + '=' * 60)
print('验证结果')
print('=' * 60)
c.execute('SELECT COUNT(*) FROM history_kleague')
print(f'history_kleague: {c.fetchone()[0]} 条')
c.execute('SELECT COUNT(*) FROM league_match WHERE league_code IN ("K1", "KLEAGUE")')
print(f'league_match: {c.fetchone()[0]} 条')
c.execute('SELECT COUNT(*) FROM team_elo_round WHERE league_code IN ("K1", "KLEAGUE")')
print(f'team_elo_round: {c.fetchone()[0]} 条')
c.execute('SELECT COUNT(*) FROM team_season_stats WHERE league_code IN ("K1", "KLEAGUE")')
print(f'team_season_stats: {c.fetchone()[0]} 条')
c.execute('SELECT COUNT(*) FROM league_elo_history WHERE league_code IN ("K1", "KLEAGUE")')
print(f'league_elo_history: {c.fetchone()[0]} 条')
c.execute("SELECT COUNT(*) FROM teams WHERE league IN ('K1', 'KLEAGUE', 'K联赛', '韩K联')")
print(f'teams: {c.fetchone()[0]} 条')

conn.close()
print('\nK联赛数据已全部清空！')
