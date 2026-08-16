# -*- coding: utf-8 -*-
"""
清空并重新导入德乙数据（完全按照Excel原样）
"""
import pandas as pd
import sqlite3
import re
import sys
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = 'football_prediction_v2.db'
EXCEL_PATH = r'c:\Users\Administrator\WorkBuddy\20260524112247\德乙_数据总表_2020-2027.xlsx'

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print('=' * 60)
print('清空德乙数据')
print('=' * 60)

# 1. 清空相关表
print('\n【1. 清空数据】')

# 清空league_match中的BUNDESLIGA2
c.execute('DELETE FROM league_match WHERE league_code="BUNDESLIGA2"')
print(f'  league_match BUNDESLIGA2: {c.rowcount}条')

# 清空history_g2
c.execute('DELETE FROM history_g2')
print(f'  history_g2: {c.rowcount}条')

# 清空team_season_stats
c.execute('DELETE FROM team_season_stats WHERE league_code="BUNDESLIGA2"')
print(f'  team_season_stats BUNDESLIGA2: {c.rowcount}条')
c.execute('DELETE FROM team_season_stats WHERE league_code="G2"')
print(f'  team_season_stats G2: {c.rowcount}条')

# 清空team_elo_round
c.execute('DELETE FROM team_elo_round WHERE league_code="BUNDESLIGA2"')
print(f'  team_elo_round BUNDESLIGA2: {c.rowcount}条')
c.execute('DELETE FROM team_elo_round WHERE league_code="G2"')
print(f'  team_elo_round G2: {c.rowcount}条')

# 清空team_elo_current
c.execute('DELETE FROM team_elo_current WHERE league_code="BUNDESLIGA2"')
print(f'  team_elo_current BUNDESLIGA2: {c.rowcount}条')
c.execute('DELETE FROM team_elo_current WHERE league_code="G2"')
print(f'  team_elo_current G2: {c.rowcount}条')

# 清空league_season
c.execute('DELETE FROM league_season WHERE league_code="BUNDESLIGA2"')
print(f'  league_season BUNDESLIGA2: {c.rowcount}条')
c.execute('DELETE FROM league_season WHERE league_code="G2"')
print(f'  league_season G2: {c.rowcount}条')

conn.commit()

# 2. 读取Excel
print('\n【2. 读取Excel】')
df = pd.read_excel(EXCEL_PATH, sheet_name='德乙总表')
print(f'  总行数: {len(df)}')

# 3. 转换赛季格式（2020-2021 -> 2021）
def convert_season(s):
    """转换赛季格式：2020-2021 -> 2021"""
    if pd.isna(s):
        return None
    s = str(s).strip()
    match = re.match(r'(\d{4})-(\d{4})', s)
    if match:
        return match.group(2)  # 返回后半部分
    return s

# 4. 提取轮次数字
def extract_round(round_str):
    """提取轮次数字"""
    if pd.isna(round_str):
        return None
    round_str = str(round_str).strip()
    # 匹配 "第X轮" 或 "第X-Y回合" 格式
    match = re.search(r'第(\d+)', round_str)
    if match:
        return int(match.group(1))
    return None

# 5. 处理比分
def parse_score(score_str):
    """解析比分字符串，返回 (home_score, away_score)"""
    if pd.isna(score_str) or score_str == '':
        return None, None
    score_str = str(score_str).strip()
    match = re.match(r'(\d+)-(\d+)', score_str)
    if match:
        return int(match.group(1)), int(match.group(2))
    return None, None

# 6. 导入数据
print('\n【3. 导入数据】')

# 用于收集所有赛季
seasons_set = set()
teams_set = set()

# 准备数据
matches = []
for _, row in df.iterrows():
    season = convert_season(row['赛季'])
    round_name = str(row['轮次']).strip() if pd.notna(row['轮次']) else ''
    round_num = extract_round(round_name)
    
    match_date = row['比赛日期']
    if pd.notna(match_date):
        if isinstance(match_date, datetime):
            match_date = match_date.strftime('%Y-%m-%d')
        else:
            match_date = str(match_date)
    
    match_time = str(row['开赛时间']).strip() if pd.notna(row['开赛时间']) else ''
    
    home_team = str(row['主队']).strip() if pd.notna(row['主队']) else ''
    away_team = str(row['客队']).strip() if pd.notna(row['客队']) else ''
    
    home_score, away_score = parse_score(row['全场比分'])
    
    # 判断状态
    if home_score is not None and away_score is not None:
        status = 'finished'
    else:
        status = 'scheduled'
    
    matches.append({
        'season': season,
        'round_name': round_name,
        'round_number': round_num,
        'match_date': match_date,
        'match_time': match_time,
        'home_team': home_team,
        'away_team': away_team,
        'home_score': home_score,
        'away_score': away_score,
        'status': status
    })
    
    seasons_set.add(season)
    teams_set.add(home_team)
    teams_set.add(away_team)

print(f'  赛季: {sorted(seasons_set)}')
print(f'  球队数: {len(teams_set)}')

# 插入league_season
print('\n【4. 插入赛季信息】')
for season in sorted(seasons_set):
    c.execute('''
        INSERT INTO league_season (league_code, league_name, season, is_current)
        VALUES (?, ?, ?, ?)
    ''', ('BUNDESLIGA2', '德乙', season, 0))
    c.execute('''
        INSERT INTO league_season (league_code, league_name, season, is_current)
        VALUES (?, ?, ?, ?)
    ''', ('G2', '德乙', season, 0))
print(f'  插入 {len(seasons_set)} 个赛季')

# 插入history_g2
print('\n【5. 插入比赛数据】')
for m in matches:
    c.execute('''
        INSERT INTO history_g2 (season, round_name, round_number, match_date, match_time,
                               home_team, away_team, home_score, away_score, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (m['season'], m['round_name'], m['round_number'], m['match_date'], m['match_time'],
          m['home_team'], m['away_team'], m['home_score'], m['away_score'], m['status']))

    # 同时插入league_match
    c.execute('''
        INSERT INTO league_match (league_code, season, round_number, round_name,
                                 home_team, away_team, home_score, away_score, match_date, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', ('BUNDESLIGA2', m['season'], m['round_number'], m['round_name'],
          m['home_team'], m['away_team'], m['home_score'], m['away_score'], m['match_date'], m['status']))
print(f'  插入 {len(matches)} 场比赛')

conn.commit()

# 7. 验证
print('\n【6. 验证数据】')
c.execute('SELECT season, COUNT(*) FROM history_g2 GROUP BY season ORDER BY season')
for r in c.fetchall():
    print(f'  {r[0]}赛季: {r[1]}场')

c.execute('SELECT COUNT(*) FROM league_match WHERE league_code="BUNDESLIGA2"')
print(f'\nleague_match BUNDESLIGA2: {c.fetchone()[0]}条')

conn.close()

print('\n' + '=' * 60)
print('导入完成！')
print('=' * 60)
