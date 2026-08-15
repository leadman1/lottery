# -*- coding: utf-8 -*-
"""
计算K联赛ELO评分
"""
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

print('=' * 60)
print('计算K联赛ELO评分')
print('=' * 60)

DB_PATH = 'football_prediction_v2.db'
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

# ELO参数
K_FACTOR = 32
HOME_ADVANTAGE = 50

# 获取所有比赛（按日期排序）
print('\n【1. 获取比赛数据】')
c.execute("""
    SELECT id, season, round_number, match_date, home_team, away_team,
           home_score, away_score
    FROM history_kleague 
    ORDER BY season, match_date, round_number
""")
matches = c.fetchall()
print(f'总比赛数: {len(matches)}')

# 初始化球队ELO
team_elo = {}

def get_elo(team_name, season):
    """获取球队ELO，没有则返回1500"""
    key = (team_name, season)
    if key not in team_elo:
        team_elo[key] = 1500
    return team_elo[key]

def update_elo(winner_elo, loser_elo, is_draw, home_elo):
    """计算ELO变化"""
    if is_draw:
        expected_home = 1 / (1 + 10 ** ((loser_elo - home_elo) / 400))
        expected_away = 1 / (1 + 10 ** ((home_elo - loser_elo) / 400))
        actual_home = 0.5
        actual_away = 0.5
    else:
        # 主队获胜
        expected_home = 1 / (1 + 10 ** ((loser_elo - home_elo) / 400))
        actual_home = 1
        actual_away = 0
    
    change_home = K_FACTOR * (actual_home - expected_home)
    return change_home

# 计算ELO
print('\n【2. 计算ELO】')
updated = 0

for match in matches:
    match_id, season, round_num, match_date, home_team, away_team, home_score, away_score = match
    
    if home_score is None or away_score is None:
        continue
    
    # 获取当前ELO
    home_elo_before = get_elo(home_team, season)
    away_elo_before = get_elo(away_team, season)
    
    # 加入主场优势
    home_elo_adjusted = home_elo_before + HOME_ADVANTAGE
    
    # 计算期望胜率
    expected_home = 1 / (1 + 10 ** ((away_elo_before - home_elo_adjusted) / 400))
    
    # 计算实际结果
    if home_score > away_score:
        actual_home = 1
        is_draw = False
    elif home_score < away_score:
        actual_home = 0
        is_draw = False
    else:
        actual_home = 0.5
        is_draw = True
    
    # 计算ELO变化
    change = K_FACTOR * (actual_home - expected_home)
    
    # 更新ELO
    home_elo_after = home_elo_before + change
    away_elo_after = away_elo_before - change
    
    # 保存到数据库
    c.execute("""
        UPDATE history_kleague 
        SET home_elo_before = ?, away_elo_before = ?,
            home_elo_after = ?, away_elo_after = ?,
            elo_change_home = ?, elo_change_away = ?
        WHERE id = ?
    """, (home_elo_before, away_elo_before, home_elo_after, away_elo_after, change, -change, match_id))
    
    # 更新内存中的ELO
    team_elo[(home_team, season)] = home_elo_after
    team_elo[(away_team, season)] = away_elo_after
    
    updated += 1

conn.commit()
print(f'更新了 {updated} 场比赛的ELO')

# 3. 同步到team_elo_round表
print('\n【3. 同步到team_elo_round表】')

# 清空K联赛的ELO数据
c.execute("DELETE FROM team_elo_round WHERE league_code='K1'")
print('  已清空 team_elo_round 中K联赛数据')

# 重新计算并插入
c.execute("""
    SELECT season, round_number, match_date, home_team, away_team, 
           home_elo_after, away_elo_after
    FROM history_kleague 
    WHERE home_elo_after IS NOT NULL
    ORDER BY season, match_date, round_number
""")

# 按赛季分组插入
inserted = 0
current_season = None
current_round = 0

for row in c.fetchall():
    season, round_num, match_date, home_team, away_team, home_elo, away_elo = row
    
    # 主队ELO记录
    c.execute("""
        INSERT INTO team_elo_round (league_code, season, round_number, team_name, 
                                    elo, match_date)
        VALUES ('K1', ?, ?, ?, ?, ?)
    """, (season, round_num, match_date, home_team, home_elo))
    
    # 客队ELO记录
    c.execute("""
        INSERT INTO team_elo_round (league_code, season, round_number, team_name,
                                    elo, match_date)
        VALUES ('K1', ?, ?, ?, ?, ?)
    """, (season, round_num, match_date, away_team, away_elo))
    
    inserted += 1

conn.commit()
print(f'  插入 {inserted} 条ELO记录')

# 4. 验证
print('\n【4. 验证结果】')
c.execute("SELECT COUNT(*) FROM history_kleague WHERE home_elo_after IS NOT NULL")
print(f'  有ELO数据的比赛: {c.fetchone()[0]}')

c.execute("SELECT COUNT(*) FROM team_elo_round WHERE league_code='K1'")
print(f'  team_elo_round表K联赛记录: {c.fetchone()[0]}')

# 显示示例
print('\n【5. ELO示例】')
c.execute("""
    SELECT match_date, home_team, away_team, home_score, away_score,
           ROUND(home_elo_before, 0), ROUND(away_elo_before, 0),
           ROUND(elo_change_home, 1)
    FROM history_kleague 
    WHERE home_elo_after IS NOT NULL
    ORDER BY match_date DESC
    LIMIT 5
""")
print('最近5场比赛的ELO:')
for row in c.fetchall():
    print(f'  {row[0]} {row[1]} vs {row[2]}: {row[3]}-{row[4]}')
    print(f'    ELO: {row[5]} → {row[5]+row[6]} (变化{row[6]})')

conn.close()
print('\nELO计算完成！')
