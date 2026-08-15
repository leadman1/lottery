import pandas as pd
import sys
import io

# 设置stdout编码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 读取Excel文件
file_path = 'c:/Users/Administrator/WorkBuddy/20260524112247/解放者杯_数据总表_2020-2026.xlsx'

df = pd.read_excel(file_path)

print(f"Shape: {df.shape}")
print(f"\nColumns ({len(df.columns)}):")
for i, col in enumerate(df.columns):
    print(f"  {i+1}. {col}")

print(f"\nFirst 5 rows:")
print(df.head().to_string())

print(f"\nData types:")
print(df.dtypes)
