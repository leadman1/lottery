# -*- coding: utf-8 -*-
"""
重新导入K联赛ELO数据到team_elo_round表
"""
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

print('=' * 60)
print('重新导入K联赛ELO数据')
print('=' * 60)

DB_PATH = 'football_prediction_v2.db'
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

# 1. 清空K联赛的ELO数据
print('\n【1. 清空旧数据】')
c.execute("DELETE FROM team_elo_round WHERE league_code='K1'")
print(f'  已清空K联赛ELO数据')

# 2. 获取所有比赛数据
print('\n【2. 获取比赛数据】')
c.execute("""
    SELECT id, season, round_number, match_date, home_team, away_team,
           home_score, away_score
    FROM history_kleague 
    WHERE home_score IS NOT NULL
    ORDER BY season, match_date, round_number
""")
matches = c.fetchall()
print(f'  获取到 {len(matches)} 场比赛')

# 3. 初始化球队ELO
K_FACTOR = 32
HOME_ADVANTAGE = 50
team_elo = {}

def get_elo(team_name, season):
    key = (team_name, season)
    if key not in team_elo:
        team_elo[key] = 1500
    return team_elo[key]

# 4. 计算并插入ELO
print('\n【3. 计算并导入ELO】')
inserted = 0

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
    elif home_score < away_score:
        actual_home = 0
    else:
        actual_home = 0.5
    
    # 计算ELO变化
    change = K_FACTOR * (actual_home - expected_home)
    
    # 更新ELO
    home_elo_after = home_elo_before + change
    away_elo_after = away_elo_before - change
    
    # 插入主队ELO（使用显式列名）
    c.execute("""
        INSERT INTO team_elo_round (league_code, season, round_number, round_name, 
                                    match_date, team_name, elo)
        VALUES ('K1', ?, ?, ?, ?, ?, ?)
    """, (season, round_num, None, match_date, home_team, home_elo_after))
    
    # 插入客队ELO
    c.execute("""
        INSERT INTO team_elo_round (league_code, season, round_number, round_name,
                                    match_date, team_name, elo)
        VALUES ('K1', ?, ?, ?, ?, ?, ?)
    """, (season, round_num, None, match_date, away_team, away_elo_after))
    
    # 更新内存中的ELO
    team_elo[(home_team, season)] = home_elo_after
    team_elo[(away_team, season)] = away_elo_after
    
    inserted += 1

conn.commit()
print(f'  导入完成: {inserted} 场比赛 ({inserted*2} 条记录)')

# 5. 验证
print('\n【4. 验证数据】')
c.execute('SELECT COUNT(*) FROM team_elo_round WHERE league_code="K1"')
print(f'  K联赛ELO记录总数: {c.fetchone()[0]}')

# 检查列顺序
c.execute('PRAGMA table_info(team_elo_round)')
print('\n  表结构:')
for i, col in enumerate(c.fetchall()):
    print(f'    {i}: {col[1]}')

# 检查数据
c.execute('''
    SELECT team_name, elo FROM team_elo_round 
    WHERE league_code="K1" AND season="2026" AND round_number=21
    ORDER BY elo DESC
    LIMIT 5
''')
print('\n  K联赛2026第21轮ELO前5:')
for row in c.fetchall():
    print(f'    {row[0]}: {row[1]:.1f}')

conn.close()
print('\n导入完成！')
