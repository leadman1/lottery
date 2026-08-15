# -*- coding: utf-8 -*-
"""
读取韩K联赛Excel数据
"""
import pandas as pd
import sqlite3
import os
import sys

# 设置stdout编码
sys.stdout.reconfigure(encoding='utf-8')

# Excel文件路径
EXCEL_DIR = r"C:\Users\Administrator\WorkBuddy\20260524112247"
DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

def read_kleague_excel():
    """读取韩K联赛Excel"""
    # 查找文件
    files = os.listdir(EXCEL_DIR)
    kleague_file = None
    for f in files:
        if 'K' in f and '2020' in f and f.endswith('.xlsx'):
            kleague_file = os.path.join(EXCEL_DIR, f)
            print(f"找到文件: {f}")
            break
    
    if not kleague_file:
        print("未找到韩K联赛Excel文件")
        return None
    
    # 读取Excel
    df = pd.read_excel(kleague_file)
    print(f"\n总记录数: {len(df)}")
    print(f"列名: {list(df.columns)}")
    
    return df

def check_database():
    """检查数据库"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # 获取history_kleague表的记录数
    c.execute("SELECT COUNT(*) FROM history_kleague")
    db_count = c.fetchone()[0]
    print(f"\n数据库记录数: {db_count}")
    
    # 获取赛季分布
    c.execute("""
        SELECT season, COUNT(*) as cnt 
        FROM history_kleague 
        GROUP BY season 
        ORDER BY season
    """)
    print("\n数据库赛季分布:")
    for r in c.fetchall():
        print(f"  {r[0]}赛季: {r[1]}场")
    
    # 检查2020年之前的数据
    c.execute("""
        SELECT DISTINCT season 
        FROM history_kleague 
        WHERE CAST(season AS INTEGER) < 2020
        ORDER BY season
    """)
    old_seasons = [r[0] for r in c.fetchall()]
    print(f"\n2020年之前的赛季: {old_seasons}")
    
    conn.close()
    return db_count

def main():
    print("=" * 70)
    print("韩K联赛数据核对")
    print("=" * 70)
    
    # 读取Excel
    excel_df = read_kleague_excel()
    if excel_df is None:
        return
    
    # 检查数据库
    db_count = check_database()
    
    # 显示Excel赛季分布
    print("\nExcel赛季分布:")
    if '赛季' in excel_df.columns:
        season_counts = excel_df['赛季'].value_counts().sort_index()
        for season, cnt in season_counts.items():
            print(f"  {season}赛季: {cnt}场")
    elif 'season' in [c.lower() for c in excel_df.columns]:
        print(excel_df['season'].value_counts().sort_index())
    
    print("\n" + "=" * 70)

if __name__ == '__main__':
    main()
