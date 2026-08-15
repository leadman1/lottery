# -*- coding: utf-8 -*-
"""
重新同步G2数据到BUNDESLIGA2
"""
import sqlite3
import os
import sys
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print('重新同步G2数据到BUNDESLIGA2:')
print('=' * 60)

# 1. 清空BUNDESLIGA2旧数据
print('\n【1. 清空BUNDESLIGA2旧数据】')
c.execute('DELETE FROM team_season_stats WHERE league_code="BUNDESLIGA2"')
print(f'  team_season_stats: {c.rowcount}条')

c.execute('DELETE FROM team_elo_round WHERE league_code="BUNDESLIGA2"')
print(f'  team_elo_round: {c.rowcount}条')

c.execute('DELETE FROM team_elo_current WHERE league_code="BUNDESLIGA2"')
print(f'  team_elo_current: {c.rowcount}条')

# 2. 从G2同步team_season_stats
print('\n【2. 同步team_season_stats】')
c.execute('''
    SELECT season, round_number, team_name, played, wins, draws, losses, 
           goals_for, goals_against, points, goal_diff,
           home_played, home_wins, home_draws, home_losses, home_goals_for, home_goals_against,
           away_played, away_wins, away_draws, away_losses, away_goals_for, away_goals_against
    FROM team_season_stats WHERE league_code="G2"
''')
stats = c.fetchall()
for s in stats:
    c.execute('''
        INSERT INTO team_season_stats (
            league_code, season, round_number, team_name, played, wins, draws, losses,
            goals_for, goals_against, points, goal_diff,
            home_played, home_wins, home_draws, home_losses, home_goals_for, home_goals_against,
            away_played, away_wins, away_draws, away_losses, away_goals_for, away_goals_against
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', ('BUNDESLIGA2',) + s)
print(f'  插入 {len(stats)} 条')

# 3. 从G2同步team_elo_round
print('\n【3. 同步team_elo_round】')
c.execute('''
    SELECT season, round_number, team_name, elo, match_date
    FROM team_elo_round WHERE league_code="G2"
''')
elo_records = c.fetchall()
print(f'  从G2读取: {len(elo_records)} 条')

for r in elo_records:
    c.execute('''
        INSERT INTO team_elo_round (league_code, season, round_number, team_name, elo, match_date)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', ('BUNDESLIGA2',) + r)
print(f'  插入 {len(elo_records)} 条')

# 4. 从G2同步team_elo_current
print('\n【4. 同步team_elo_current】')
now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
c.execute('''
    SELECT team_name, elo_rating, elo_initial
    FROM team_elo_current WHERE league_code="G2"
''')
elo_current = c.fetchall()
for team_name, elo_rating, elo_initial in elo_current:
    c.execute('''
        INSERT INTO team_elo_current (team_name, league_code, league_name, elo_rating, elo_initial, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (team_name, 'BUNDESLIGA2', '德乙', elo_rating, elo_initial, now, now))
print(f'  插入 {len(elo_current)} 条')

conn.commit()

# 5. 验证
print('\n【5. 验证】')
c.execute('SELECT COUNT(*) FROM team_season_stats WHERE league_code="BUNDESLIGA2"')
print(f'  team_season_stats: {c.fetchone()[0]}条')

c.execute('SELECT COUNT(*) FROM team_elo_round WHERE league_code="BUNDESLIGA2"')
print(f'  team_elo_round: {c.fetchone()[0]}条')

c.execute('SELECT COUNT(*) FROM team_elo_current WHERE league_code="BUNDESLIGA2"')
print(f'  team_elo_current: {c.fetchone()[0]}条')

# 6. 检查每轮Elo记录数
print('\n【6. 检查每轮Elo记录数】')
c.execute('''
    SELECT round_number, COUNT(*) as cnt 
    FROM team_elo_round 
    WHERE league_code="BUNDESLIGA2" AND season="2026" 
    GROUP BY round_number 
    ORDER BY round_number
    LIMIT 5
''')
print('2026赛季前5轮:')
for r in c.fetchall():
    print(f'  第{r[0]}轮: {r[1]}条')

conn.close()

print('\n' + '=' * 60)
print('同步完成！')
print('=' * 60)
