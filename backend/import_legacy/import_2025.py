# -*- coding: utf-8 -*-
"""只导入2025赛季K联赛数据"""
import sqlite3
import openpyxl
import sys
sys.stdout.reconfigure(encoding='utf-8')

EXCEL_PATH = r'c:\Users\Administrator\WorkBuddy\20260524112247\韩K联_数据总表_2020-2026.xlsx'
DB_PATH = 'football_prediction_v2.db'

print('=== 导入2025赛季K联赛数据 ===')

# 打开Excel
wb = openpyxl.load_workbook(EXCEL_PATH)
ws = wb.active

# 获取表头
headers = []
for col in range(1, ws.max_column + 1):
    headers.append(ws.cell(1, col).value)

# 找到关键列索引
season_idx = headers.index('赛季')
round_idx = headers.index('轮次')
date_idx = headers.index('比赛日期')
home_idx = headers.index('主队')
away_idx = headers.index('客队')

# 连接数据库
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

imported = 0
for row_num in range(2, ws.max_row + 1):
    season = ws.cell(row_num, season_idx + 1).value
    
    # 只导入2025赛季
    if season != 2025:
        continue
    
    round_val = ws.cell(row_num, round_idx + 1).value
    match_date = ws.cell(row_num, date_idx + 1).value
    home_team = ws.cell(row_num, home_idx + 1).value
    away_team = ws.cell(row_num, away_idx + 1).value
    
    if not home_team:
        continue
    
    # 插入history_kleague
    c.execute("""
        INSERT INTO history_kleague (
            league_code, season, round_name, match_date, home_team, away_team
        ) VALUES (?, ?, ?, ?, ?, ?)
    """, (
        'K1', 
        str(season), 
        str(round_val) if round_val else None,
        str(match_date) if match_date else None,
        home_team,
        away_team
    ))
    imported += 1

conn.commit()

# 获取刚插入的记录ID并同步到league_match
c.execute('SELECT id, round_name FROM history_kleague WHERE league_code=? AND season=?', ('K1', '2025'))
records = c.fetchall()

for record_id, round_name in records:
    c.execute("""
        INSERT INTO league_match (
            match_id, league_code, season, round_number, round_name,
            home_team, away_team, match_date, status, created_at
        )
        SELECT 
            ? || '_' || id,
            league_code, season, id, round_name,
            home_team, away_team, match_date, 'FINISHED', datetime('now')
        FROM history_kleague WHERE id=?
    """, ('K1', record_id))

# 创建赛季记录
c.execute('INSERT OR IGNORE INTO league_season (league_code, season, is_current) VALUES (?, ?, 0)', ('K1', '2025'))

conn.commit()
conn.close()
wb.close()

print(f'导入完成: {imported} 条')
