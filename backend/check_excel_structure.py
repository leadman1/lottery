# -*- coding: utf-8 -*-
"""
检查Excel文件结构
"""
import pandas as pd
import sys

sys.stdout.reconfigure(encoding='utf-8')

# 读取Excel文件
file_path = r'c:\Users\Administrator\WorkBuddy\20260524112247\德乙_数据总表_2020-2027.xlsx'

try:
    # 读取所有sheet
    xls = pd.ExcelFile(file_path)
    print('Excel文件结构:')
    print('=' * 60)
    print(f'Sheet数量: {len(xls.sheet_names)}')
    print(f'Sheet名称: {xls.sheet_names}')
    
    # 检查每个sheet的结构
    for sheet in xls.sheet_names:
        df = pd.read_excel(file_path, sheet_name=sheet)
        print(f'\n【{sheet}】')
        print(f'  行数: {len(df)}')
        print(f'  列数: {len(df.columns)}')
        print(f'  列名: {list(df.columns)}')
        if len(df) > 0:
            print(f'  前2行:')
            print(df.head(2).to_string())
except Exception as e:
    print(f'读取失败: {e}')
