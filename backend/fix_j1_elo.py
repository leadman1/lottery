# -*- coding: utf-8 -*-
"""
修复J1联赛Elo数据 - 更新team_elo_current表
"""
import sqlite3
import os
import sys
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print("=" * 60)
print("修复J1联赛Elo数据")
print("=" * 60)

# 1. 从team_elo_round获取最新赛季的Elo
print("\n【1. 获取J1最新赛季Elo】")
c.execute('''
    SELECT t.team_name, t.elo, t.season, t.round_number
    FROM team_elo_round t
    INNER JOIN (
        SELECT team_name, MAX(season || '-' || round_number) as max_season_round
        FROM team_elo_round
        WHERE league_code='J1'
        GROUP BY team_name
    ) latest ON t.team_name = latest.team_name 
        AND (t.season || '-' || t.round_number) = latest.max_season_round
    WHERE t.league_code = 'J1'
''')
j1_teams = c.fetchall()
print(f"   球队数: {len(j1_teams)}")

# 2. 检查是否需要删除旧的J1数据
print("\n【2. 清理旧数据】")
c.execute("DELETE FROM team_elo_current WHERE league_code='J1'")
print(f"   删除J1旧数据: {c.rowcount}条")

# 3. 插入新的Elo数据
print("\n【3. 插入新数据】")
now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
inserted = 0
for team_name, elo, season, round_number in j1_teams:
    # 计算比赛场次等统计
    c.execute('''
        SELECT COUNT(*) FROM history_j1 
        WHERE season=? AND (home_team=? OR away_team=?) AND home_score IS NOT NULL
    ''', (season, team_name, team_name))
    match_count = c.fetchone()[0]
    
    c.execute('''
        SELECT COUNT(*) FROM history_j1 
        WHERE season=? AND home_team=? AND home_score > away_score
    ''', (season, team_name))
    home_wins = c.fetchone()[0]
    
    c.execute('''
        SELECT COUNT(*) FROM history_j1 
        WHERE season=? AND away_team=? AND away_score > home_score
    ''', (season, team_name))
    away_wins = c.fetchone()[0]
    
    win_count = home_wins + away_wins
    
    c.execute('''
        INSERT INTO team_elo_current (
            team_name, league_code, league_name, elo_rating, elo_initial,
            match_count, win_count, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (team_name, 'J1', '日职', round(elo, 2), 1500.0, match_count, win_count, now, now))
    inserted += 1

conn.commit()
print(f"   插入: {inserted}条")

# 4. 验证
print("\n【4. 验证结果】")
c.execute("SELECT team_name, elo_rating FROM team_elo_current WHERE league_code='J1' ORDER BY elo_rating DESC LIMIT 5")
print("   J1 Elo排行前5:")
for r in c.fetchall():
    print(f"   {r[0]}: {r[1]}")

conn.close()
print("\n" + "=" * 60)
print("J1 Elo数据修复完成！")
print("=" * 60)
