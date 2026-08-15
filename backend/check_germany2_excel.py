# -*- coding: utf-8 -*-
"""
检查德乙Excel数据
"""
import pandas as pd
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

EXCEL_PATH = r"c:\Users\Administrator\WorkBuddy\20260524112247\德乙_数据总表_2020-2027.xlsx"

print('检查德乙Excel数据:')
print('=' * 60)

# 读取Excel
df = pd.read_excel(EXCEL_PATH, sheet_name=None)
print(f'工作表: {list(df.keys())}')

for sheet_name, sheet_df in df.items():
    print(f'\n【{sheet_name}】')
    print(f'  行数: {len(sheet_df)}')
    print(f'  列名: {list(sheet_df.columns)}')
    
    # 赛季分布
    if '赛季' in sheet_df.columns:
        print(f'\n  赛季分布:')
        print(sheet_df['赛季'].value_counts().sort_index())
    
    # 查看前3行
    print('\n  数据样例:')
    print(sheet_df.head(3).to_string())
    
    # 轮次分布
    if '轮次' in sheet_df.columns:
        print(f'\n  轮次分布:')
        print(sheet_df['轮次'].value_counts().sort_index())
