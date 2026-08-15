# -*- coding: utf-8 -*-
import openpyxl
import sys
sys.stdout.reconfigure(encoding='utf-8')

EXCEL_PATH = r'c:\Users\Administrator\WorkBuddy\20260524112247\韩K联_数据总表_2020-2026.xlsx'

wb = openpyxl.load_workbook(EXCEL_PATH)
ws = wb.active

print('=== Excel表头 ===')
for col in range(1, min(10, ws.max_column + 1)):
    val = ws.cell(1, col).value
    print(f'  列{col}: {val}')

print('\n=== 前5行数据 ===')
headers = []
for col in range(1, ws.max_column + 1):
    headers.append(ws.cell(1, col).value)

for row in range(2, 7):
    print(f'\n第{row}行:')
    for i, h in enumerate(headers[:6]):
        val = ws.cell(row, i + 1).value
        print(f'  {h}: {val}')

wb.close()
