# -*- coding: utf-8 -*-
"""
直接测试Excel导入
"""
import sqlite3
import openpyxl
import sys
sys.stdout.reconfigure(encoding='utf-8')

EXCEL_PATH = r'c:\Users\Administrator\WorkBuddy\20260524112247\韩K联_数据总表_2020-2026.xlsx'

print('=== 测试Excel导入 ===')

# 打开Excel
wb = openpyxl.load_workbook(EXCEL_PATH)
ws = wb.active

print(f'工作表: {ws.title}')
print(f'总行数: {ws.max_row}')
print(f'总列数: {ws.max_column}')

# 获取表头
print('\n=== 表头 ===')
headers = []
for col in range(1, ws.max_column + 1):
    val = ws.cell(1, col).value
    headers.append(str(val).strip() if val else f'列{col}')
    print(f'  {col}: {headers[-1]}')

# 检查关键列
print('\n=== 关键列检查 ===')
key_cols = ['赛季', '轮次', '比赛日期', '主队', '客队']
for key in key_cols:
    if key in headers:
        idx = headers.index(key)
        val = ws.cell(2, idx + 1).value
        print(f'  {key}: 列{idx+1} = {val}')
    else:
        print(f'  {key}: 未找到')

# 检查前5行数据
print('\n=== 前5行数据 ===')
for row in range(2, min(7, ws.max_row + 1)):
    season = ws.cell(row, headers.index('赛季') + 1).value
    round_num = ws.cell(row, headers.index('轮次') + 1).value
    date = ws.cell(row, headers.index('比赛日期') + 1).value
    home = ws.cell(row, headers.index('主队') + 1).value
    away = ws.cell(row, headers.index('客队') + 1).value
    print(f'  Row {row}: {season}, {round_num}, {date}, {home} vs {away}')

# 模拟导入逻辑
print('\n=== 模拟导入 ===')
inserted = 0
errors = []

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

for row_num in range(2, ws.max_row + 1):
    try:
        season = ws.cell(row_num, headers.index('赛季') + 1).value
        round_str = ws.cell(row_num, headers.index('轮次') + 1).value
        match_date = ws.cell(row_num, headers.index('比赛日期') + 1).value
        home_team = ws.cell(row_num, headers.index('主队') + 1).value
        away_team = ws.cell(row_num, headers.index('客队') + 1).value
        
        if not season:
            errors.append(f'Row {row_num}: 无赛季')
            continue
        
        if not home_team or not away_team:
            errors.append(f'Row {row_num}: 球队为空')
            continue
        
        # 解析轮次
        import re
        if round_str:
            match = re.search(r'(\d+)', str(round_str))
            round_num = int(match.group(1)) if match else 1
        else:
            round_num = 1
        
        # 插入数据库
        c.execute("""
            INSERT INTO history_kleague (
                league_code, season, round_number, match_date,
                home_team, away_team
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, ('K1', str(season), round_num, match_date, home_team, away_team))
        
        inserted += 1
        
        if inserted <= 5:
            print(f'  插入: {season} 第{round_num}轮 {home_team} vs {away_team}')
        
    except Exception as e:
        errors.append(f'Row {row_num}: {str(e)}')

conn.commit()
conn.close()

print(f'\n总插入: {inserted} 条')
print(f'总错误: {len(errors)} 条')
if errors:
    print('前5个错误:')
    for err in errors[:5]:
        print(f'  {err}')

wb.close()
