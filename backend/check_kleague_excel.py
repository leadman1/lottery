# -*- coding: utf-8 -*-
import pandas as pd
import sys
sys.stdout.reconfigure(encoding='utf-8')

print('=== 检查韩K联Excel文件结构 ===')
print()

# 读取Excel文件
file_path = r'c:\Users\Administrator\WorkBuddy\20260524112247\韩K联_数据总表_2020-2026.xlsx'
df = pd.read_excel(file_path)

print(f'总行数: {len(df)}')
print(f'总列数: {len(df.columns)}')
print()
print('所有字段:')
for i, col in enumerate(df.columns):
    print(f'  {i+1}. {col}')

print()
print('=' * 60)
print('前5行数据:')
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
print(df.head(5).to_string())

print()
print('=' * 60)
print('数据类型:')
print(df.dtypes)
