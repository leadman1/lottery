# -*- coding: utf-8 -*-
"""
清理韩K联赛数据
1. 删除2020之前的赛季数据
2. 用Excel数据替换/补充2020及之后的数据
"""
import pandas as pd
import sqlite3
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

EXCEL_DIR = r"C:\Users\Administrator\WorkBuddy\20260524112247"
DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

def cleanup_kleague_data():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    print("=" * 70)
    print("韩K联赛数据清理")
    print("=" * 70)
    
    # 1. 删除2020之前的赛季
    print("\n1. 删除2020之前的赛季数据")
    c.execute("DELETE FROM history_kleague WHERE CAST(season AS INTEGER) < 2020")
    deleted_old = c.rowcount
    print(f"   已删除 {deleted_old} 条 2020之前的记录")
    
    # 2. 获取Excel数据
    print("\n2. 读取Excel数据")
    files = os.listdir(EXCEL_DIR)
    kleague_file = None
    for f in files:
        if 'K' in f and '2020' in f and f.endswith('.xlsx'):
            kleague_file = os.path.join(EXCEL_DIR, f)
            break
    
    if not kleague_file:
        print("   未找到韩K联赛Excel文件")
        conn.close()
        return
    
    df = pd.read_excel(kleague_file)
    print(f"   Excel总记录: {len(df)} 条")
    
    # 3. 清空2020及之后的数据库数据
    print("\n3. 清空数据库2020及之后的数据")
    c.execute("DELETE FROM history_kleague WHERE CAST(season AS INTEGER) >= 2020")
    deleted_new = c.rowcount
    print(f"   已清空 {deleted_new} 条记录")
    
    # 4. 准备插入Excel数据
    print("\n4. 导入Excel数据到数据库")
    
    inserted = 0
    for idx, row in df.iterrows():
        try:
            # 解析比分
            full_score = str(row.get('全场比分', ''))
            half_score = str(row.get('半场比分', ''))
            
            home_score = None
            away_score = None
            if '-' in full_score:
                parts = full_score.split('-')
                if len(parts) == 2:
                    try:
                        home_score = int(parts[0].strip())
                        away_score = int(parts[1].strip())
                    except:
                        pass
            
            # 解析轮次
            round_num = row.get('轮次')
            if pd.isna(round_num):
                round_num = None
            
            # 比赛日期
            match_date = row.get('比赛日期')
            if pd.isna(match_date):
                match_date = None
            else:
                match_date = str(match_date)[:10]  # 只取日期部分
            
            # 插入数据
            c.execute('''
                INSERT INTO history_kleague 
                (season, round_number, match_date, home_team, away_team, home_score, away_score, result, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
            ''', (
                str(row.get('赛季', '')),
                round_num,
                match_date,
                str(row.get('主队', '')),
                str(row.get('客队', '')),
                home_score,
                away_score,
                'H' if home_score and away_score and home_score > away_score else 
                 'A' if home_score and away_score and home_score < away_score else 'D'
            ))
            inserted += 1
            
        except Exception as e:
            print(f"   导入第{idx+1}行失败: {e}")
    
    conn.commit()
    
    # 5. 验证结果
    print("\n5. 验证结果")
    c.execute("SELECT COUNT(*) FROM history_kleague")
    total = c.fetchone()[0]
    print(f"   当前总记录: {total} 条")
    
    c.execute("""
        SELECT season, COUNT(*) as cnt 
        FROM history_kleague 
        GROUP BY season 
        ORDER BY season
    """)
    print("\n   当前赛季分布:")
    for r in c.fetchall():
        print(f"     {r[0]}赛季: {r[1]}场")
    
    conn.close()
    
    print("\n" + "=" * 70)
    print(f"数据清理完成！共导入 {inserted} 条记录")
    print("=" * 70)

if __name__ == '__main__':
    cleanup_kleague_data()
