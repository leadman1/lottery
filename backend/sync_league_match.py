# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== 同步到league_match ===')

# 同步到 league_match
c.execute('''
    INSERT OR REPLACE INTO league_match (
        match_id, league_code, season, round_number, round_name,
        home_team, away_team, match_date, status, created_at
    )
    SELECT 
        league_code || '_' || id,
        league_code, season, id, round_name,
        home_team, away_team, match_date, 'FINISHED', datetime('now')
    FROM history_kleague WHERE league_code='K1'
''')

# 创建赛季记录
c.execute('''
    INSERT OR IGNORE INTO league_season (league_code, season, is_current)
    SELECT DISTINCT league_code, season, 0 FROM history_kleague WHERE league_code='K1'
''')

conn.commit()

# 验证
c.execute('SELECT COUNT(*) FROM league_match WHERE league_code=?', ('K1',))
print(f'league_match: {c.fetchone()[0]} 条')

c.execute('SELECT COUNT(*) FROM league_season WHERE league_code=?', ('K1',))
print(f'league_season: {c.fetchone()[0]} 个赛季')

conn.close()
print('\n同步完成!')
