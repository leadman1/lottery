# -*- coding: utf-8 -*-
"""直接测试Excel导入到数据库"""
import sqlite3
import openpyxl
import sys
sys.stdout.reconfigure(encoding='utf-8')

EXCEL_PATH = r'c:\Users\Administrator\WorkBuddy\20260524112247\韩K联_数据总表_2020-2026.xlsx'
DB_PATH = 'football_prediction_v2.db'

print('=== 直接导入Excel数据 ===')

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

print(f'赛季列: {season_idx+1}')
print(f'轮次列: {round_idx+1}')
print(f'日期列: {date_idx+1}')
print(f'主队列: {home_idx+1}')
print(f'客队列: {away_idx+1}')

# 连接数据库
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

imported = 0
for row_num in range(2, ws.max_row + 1):
    season = ws.cell(row_num, season_idx + 1).value
    round_val = ws.cell(row_num, round_idx + 1).value
    match_date = ws.cell(row_num, date_idx + 1).value
    home_team = ws.cell(row_num, home_idx + 1).value
    away_team = ws.cell(row_num, away_idx + 1).value
    
    if not season or not home_team:
        continue
    
    # 直接插入，保留原始轮次值
    c.execute("""
        INSERT INTO history_kleague (
            league_code, season, round_name, round_number, match_date,
            home_team, away_team
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        'K1', 
        str(season), 
        str(round_val),  # 原始轮次名称
        1,  # 数字轮次（便于排序）
        str(match_date) if match_date else None,
        home_team,
        away_team
    ))
    imported += 1

conn.commit()
conn.close()
wb.close()

print(f'\n导入完成: {imported} 条')
