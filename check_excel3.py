# -*- coding: utf-8 -*-
import pandas as pd
import sys
sys.stdout.reconfigure(encoding='utf-8')

# 读取韩K联Excel文件
file_path = r'C:\Users\Administrator\WorkBuddy\20260524112247\韩K联_数据总表_2020-2026.xlsx'

df = pd.read_excel(file_path)

print('Excel columns (index: name):')
for i, col in enumerate(df.columns):
    print('  %d: %s' % (i, repr(col)))

print()
print('Row 0 (header) sample:')
for i, val in enumerate(df.iloc[0]):
    if pd.notna(val):
        print('  %d: %s' % (i, val))
