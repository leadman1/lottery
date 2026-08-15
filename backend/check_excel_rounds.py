# -*- coding: utf-8 -*-
import openpyxl
import sys
sys.stdout.reconfigure(encoding='utf-8')

EXCEL_PATH = r'c:\Users\Administrator\WorkBuddy\20260524112247\韩K联_数据总表_2020-2026.xlsx'

wb = openpyxl.load_workbook(EXCEL_PATH)
ws = wb.active

# 获取表头
headers = []
for col in range(1, ws.max_column + 1):
    val = ws.cell(1, col).value
    headers.append(str(val).strip() if val else f'列{col}')

season_idx = headers.index('赛季')
round_idx = headers.index('轮次')
date_idx = headers.index('比赛日期')
home_idx = headers.index('主队')

print('=== 检查2020赛季轮次 ===\n')

current_season = None
round_data = {}
for row in range(2, ws.max_row + 1):
    season = ws.cell(row, season_idx + 1).value
    round_val = ws.cell(row, round_idx + 1).value
    date = ws.cell(row, date_idx + 1).value
    home = ws.cell(row, home_idx + 1).value
    
    if season == 2020:
        key = str(round_val).strip()
        if key not in round_data:
            round_data[key] = []
        round_data[key].append((date, home))

print(f'2020赛季共{len(round_data)}种轮次值:\n')
for k, v in sorted(round_data.items(), key=lambda x: x[0]):
    print(f'{k}: {len(v)}场')
    for d, t in v[:3]:  # 显示前3场
        print(f'    {d} {t}')
    if len(v) > 3:
        print(f'    ...')

wb.close()
