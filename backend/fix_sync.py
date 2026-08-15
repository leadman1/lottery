# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=== 检查数据状态 ===')

# 检查history_kleague中K1数据
c.execute('SELECT COUNT(*) FROM history_kleague WHERE league_code=?', ('K1',))
print(f'history_kleague K1: {c.fetchone()[0]}条')

# 检查league_match中K1数据
c.execute('SELECT COUNT(*) FROM league_match WHERE league_code=?', ('K1',))
print(f'league_match K1: {c.fetchone()[0]}条')

# 重新同步
print('\n=== 重新同步到league_match ===')
c.execute('DELETE FROM league_match WHERE league_code=?', ('K1',))

c.execute('''
    INSERT INTO league_match (
        match_id, league_code, season, round_number, round_name,
        home_team, away_team, match_date, status, created_at
    )
    SELECT 
        league_code || '_' || id,
        league_code, season, id, round_name,
        home_team, away_team, match_date, 'FINISHED', datetime('now')
    FROM history_kleague WHERE league_code='K1'
''')
print(f'插入: {c.rowcount}条')

conn.commit()

# 验证
c.execute('SELECT COUNT(*) FROM league_match WHERE league_code=?', ('K1',))
print(f'league_match K1验证: {c.fetchone()[0]}条')

# 查看样本
print('\n=== 样本数据 ===')
c.execute('''
    SELECT season, round_name, home_team, away_team, match_date
    FROM league_match WHERE league_code=? LIMIT 5
''', ('K1',))
for row in c.fetchall():
    print(f'  {row}')

conn.close()
print('\n完成!')
