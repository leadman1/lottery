# -*- coding: utf-8 -*-
"""从德甲Excel数据表导入到数据库"""
import sqlite3
import openpyxl
import sys
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8')

TARGET_DB = r"E:\AI编程\彩票系统V1.0（qoder）\backend\football_prediction_v2.db"
EXCEL_FILE = r"c:\Users\Administrator\WorkBuddy\20260524112247\德甲_数据总表_2020-2027.xlsx"

LEAGUE_CODE = "BUNDESLIGA"

def import_from_excel():
    """从Excel导入数据"""
    wb = openpyxl.load_workbook(EXCEL_FILE, data_only=True)
    ws = wb.active
    
    # 读取表头
    headers = [cell.value for cell in ws[1]]
    print(f"表头: {headers[:10]}...")
    print(f"总列数: {len(headers)}")
    
    # 建立列索引映射
    col_map = {}
    for i, h in enumerate(headers):
        if h:
            col_map[h] = i
    
    print(f"\n列映射: {col_map}")
    
    conn = sqlite3.connect(TARGET_DB)
    c = conn.cursor()
    
    imported = 0
    skipped = 0
    
    for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        try:
            # 获取各字段值
            season = row[col_map.get('赛季', 0)]
            round_num = row[col_map.get('轮次', 1)]
            match_date_raw = row[col_map.get('比赛日期', 2)]
            start_time = row[col_map.get('开始时间', 3)]
            home_team = row[col_map.get('主队', 4)]
            away_team = row[col_map.get('客队', 5)]
            home_en = row[col_map.get('主队(英)', 6)]
            away_en = row[col_map.get('客队(英)', 7)]
            full_score = row[col_map.get('全场比分', 8)]
            half_score = row[col_map.get('半场比分', 9)]
            
            # 解析比分
            home_score = None
            away_score = None
            if full_score:
                parts = str(full_score).split('-')
                if len(parts) == 2:
                    try:
                        home_score = int(parts[0].strip())
                        away_score = int(parts[1].strip())
                    except:
                        pass
            
            # 判断结果
            if home_score is not None and away_score is not None:
                if home_score > away_score:
                    result = "home_win"
                elif home_score < away_score:
                    result = "away_win"
                else:
                    result = "draw"
            else:
                result = None
            
            # 解析日期
            if isinstance(match_date_raw, datetime):
                match_date = match_date_raw.strftime('%Y-%m-%d')
            else:
                match_date = str(match_date_raw)[:10] if match_date_raw else None
            
            # 跳过无效数据
            if not home_team or not away_team or not match_date:
                skipped += 1
                continue
            
            # 生成match_id
            match_id = f"BUNDESLIGA_{season}_{round_num}_{row_num}"
            
            # 轮次名称
            round_name = f"第{round_num}轮" if round_num else None
            
            # 插入/更新数据
            c.execute("""
                INSERT OR REPLACE INTO league_match (
                    match_id, league_code, season, round_number, round_name,
                    home_team, away_team, home_score, away_score,
                    match_date, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                match_id, LEAGUE_CODE, season, round_num, round_name,
                home_team, away_team, home_score, away_score,
                match_date, result
            ))
            
            imported += 1
            
        except Exception as e:
            if skipped < 5:
                print(f"第{row_num}行处理失败: {e}")
            skipped += 1
    
    conn.commit()
    conn.close()
    
    print(f"\n导入完成: 成功 {imported} 条, 跳过 {skipped} 条")
    return imported

def verify():
    """验证结果"""
    conn = sqlite3.connect(TARGET_DB)
    c = conn.cursor()
    
    # 按赛季和轮次统计
    c.execute("""
        SELECT season, round_number, COUNT(*) as cnt
        FROM league_match 
        WHERE league_code = ?
        GROUP BY season, round_number
        ORDER BY season, round_number
        LIMIT 20
    """, (LEAGUE_CODE,))
    
    print("\n前20个赛季-轮次:")
    for row in c.fetchall():
        print(f"  {row[0]} 第{row[1]}轮: {row[2]}场")
    
    # 检查哪些赛季有轮次数据
    c.execute("""
        SELECT DISTINCT season, 
               COUNT(DISTINCT round_number) as rounds,
               COUNT(*) as matches
        FROM league_match 
        WHERE league_code = ?
        GROUP BY season
        ORDER BY season
    """, (LEAGUE_CODE,))
    
    print("\n各赛季轮次统计:")
    for row in c.fetchall():
        print(f"  {row[0]}: {row[1]}轮, {row[2]}场")
    
    conn.close()

if __name__ == "__main__":
    print("=" * 50)
    print("从德甲Excel数据表导入数据")
    print("=" * 50)
    
    imported = import_from_excel()
    verify()
