# -*- coding: utf-8 -*-
import pandas as pd

# 读取韩K联Excel文件
file_path = r'C:\Users\Administrator\WorkBuddy\20260524112247\韩K联_数据总表_2020-2026.xlsx'

df = pd.read_excel(file_path)

print('Excel列名:')
for i, col in enumerate(df.columns):
    print('  %d: %s' % (i, col))

print()
print('Column B (index 1) unique values (first 20):')
print(df.iloc[:, 1].unique()[:20])
