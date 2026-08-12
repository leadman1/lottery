# -*- coding: utf-8 -*-
import pandas as pd

# 读取韩K联Excel文件
file_path = r'C:\Users\Administrator\WorkBuddy\20260524112247\韩K联_数据总表_2020-2026.xlsx'

# 读取所有sheet
xlsx = pd.ExcelFile(file_path)
print('Sheet names:', xlsx.sheet_names)

# 读取第一个sheet
df = pd.read_excel(file_path, sheet_name=0, header=None)

print()
print('First 5 rows (all columns):')
print(df.head())

print()
print('Column A and B (first 20 rows):')
print(df.iloc[:20, :3])
