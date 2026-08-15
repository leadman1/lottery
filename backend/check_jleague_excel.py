# -*- coding: utf-8 -*-
"""
检查日职Excel数据
"""
import pandas as pd
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

EXCEL_PATH = r"C:\Users\Administrator\WorkBuddy\20260524112247\日职_数据总表_2020-2027.xlsx"

def check_jleague_excel():
    print("=" * 70)
    print("日职数据总表检查")
    print("=" * 70)
    
    # 读取Excel
    df = pd.read_excel(EXCEL_PATH, sheet_name=None)
    print(f"\n工作表: {list(df.keys())}")
    
    for sheet_name, sheet_df in df.items():
        print(f"\n【{sheet_name}】")
        print(f"  行数: {len(sheet_df)}")
        print(f"  列名: {list(sheet_df.columns)}")
        
        # 查看前3行
        print("\n  数据样例:")
        print(sheet_df.head(3).to_string())
        
        # 赛季分布
        for col in ['赛季', 'season', '赛季 ']:
            if col in sheet_df.columns:
                print(f"\n  赛季分布:")
                print(sheet_df[col].value_counts().sort_index())
                break

if __name__ == '__main__':
    check_jleague_excel()
