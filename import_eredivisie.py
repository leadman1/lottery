# -*- coding: utf-8 -*-
"""
荷甲数据导入脚本
从Excel文件导入完整的荷甲比赛数据（包括初赔、终赔、亚盘初盘终盘）

使用方法:
    python import_eredivisie.py

Excel文件要求列:
    赛季, 轮次, 比赛日期, 开赛时间, 主队, 客队, 主队(英), 客队(英)
    全场比分, 半场比分, 比分校验, N1核对
    澳初_盘口, 澳初_上盘水, 澳初_下盘水, 澳初_时间
    澳终_盘口, 澳终_上盘水, 澳终_下盘水, 亚盘来源
    欧赔_公司, 欧初_胜, 欧初_平, 欧初_负, 欧终_胜, 欧终_平, 欧终_负
    竞彩_初赔(胜平负), 竞彩_终赔(胜平负), 竞彩_初赔(让球胜负平), 竞彩_终赔(让球胜负平)
"""

import os
import sqlite3
import pandas as pd
from datetime import datetime

# 配置
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
EXCEL_PATH = r'c:\Users\Administrator\WorkBuddy\20260524112247\荷甲_数据总表_2020-2027.xlsx'
DB_PATH = os.path.join(SCRIPT_DIR, 'database', '荷甲', 'eredivisie.db')


def create_database():
    """创建新的荷甲数据库结构"""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 删除旧表（如果存在）
    cursor.execute("DROP TABLE IF EXISTS matches")
    cursor.execute("DROP TABLE IF EXISTS leagues")
    
    # 创建联赛表
    cursor.execute("""
        CREATE TABLE leagues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            chinese_name TEXT NOT NULL,
            country TEXT DEFAULT '荷兰',
            full_name TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # 插入联赛数据
    cursor.execute("""
        INSERT INTO leagues (code, name, chinese_name, country, full_name) 
        VALUES ('NL1', 'Eredivisie', '荷兰甲级联赛', '荷兰', '荷兰甲级联赛')
    """)
    
    # 创建比赛表（包含初赔、终赔、亚盘初盘终盘，同时兼容历史规律模块）
    cursor.execute("""
        CREATE TABLE matches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            league_code TEXT NOT NULL DEFAULT 'NL1',
            season TEXT NOT NULL,
            round_num INTEGER NOT NULL,
            match_date TEXT NOT NULL,
            match_time TEXT,
            
            -- 球队信息
            home_team TEXT NOT NULL,
            away_team TEXT NOT NULL,
            home_team_en TEXT,
            away_team_en TEXT,
            
            -- 比分信息
            score_home INTEGER,
            score_away INTEGER,
            ht_score_home INTEGER,
            ht_score_away INTEGER,
            ht_result TEXT,
            score_status TEXT DEFAULT 'verified',
            
            -- 欧赔初赔
            eu_initial_home REAL,
            eu_initial_draw REAL,
            eu_initial_away REAL,
            
            -- 欧赔终赔
            eu_final_home REAL,
            eu_final_draw REAL,
            eu_final_away REAL,
            eu_bookmaker TEXT,
            
            -- 亚盘初盘
            ah_initial_handicap TEXT,
            ah_initial_home_odds REAL,
            ah_initial_away_odds REAL,
            ah_initial_time TEXT,
            
            -- 亚盘终盘
            ah_final_handicap TEXT,
            ah_final_home_odds REAL,
            ah_final_away_odds REAL,
            ah_source TEXT,
            
            -- 竞彩赔率
            jc_initial_had TEXT,
            jc_final_had TEXT,
            jc_initial_hhad TEXT,
            jc_final_hhad TEXT,
            
            -- 兼容历史规律模块的标准字段 (使用初赔数据)
            odd_home REAL,
            odd_draw REAL,
            odd_away REAL,
            ah_handicap REAL,
            ah_home_odds REAL,
            ah_away_odds REAL,
            p_over_25 REAL,
            p_under_25 REAL,
            
            -- 元数据
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            source_row INTEGER,
            
            -- 唯一约束
            UNIQUE(season, round_num, home_team, match_date)
        )
    """)
    
    # 创建索引
    cursor.execute("CREATE INDEX idx_matches_season ON matches(season)")
    cursor.execute("CREATE INDEX idx_matches_round ON matches(round_num)")
    cursor.execute("CREATE INDEX idx_matches_date ON matches(match_date)")
    cursor.execute("CREATE INDEX idx_matches_team ON matches(home_team, away_team)")
    
    conn.commit()
    conn.close()
    
    print(f"[OK] Database structure created: {DB_PATH}")


def parse_score(score_str):
    """解析比分字符串，返回 (home, away) 或 (None, None)"""
    if pd.isna(score_str) or score_str == '' or score_str == '待采集':
        return None, None
    
    try:
        parts = str(score_str).split('-')
        if len(parts) == 2:
            home = int(parts[0].strip())
            away = int(parts[1].strip())
            return home, away
    except (ValueError, AttributeError):
        pass
    
    return None, None


def parse_handicap(handicap_str):
    """解析亚盘盘口字符串"""
    if pd.isna(handicap_str) or handicap_str == '' or handicap_str == '待采集':
        return None
    
    return str(handicap_str).strip()


def parse_handicap_value(handicap_str):
    """解析亚盘盘口为数值（用于历史规律模块）
    平手=0, 半球=0.5, 一球=1, 球半=1.5, 两球=2, 受让半球/一球=-0.75 等
    """
    if pd.isna(handicap_str) or handicap_str == '' or handicap_str == '待采集':
        return None
    
    hc = str(handicap_str).strip()
    
    # 受让情况（客队让球）
    is_received = False
    if '受让' in hc:
        is_received = True
        hc = hc.replace('受让', '')
    
    # 解析数值
    value = 0.0
    if '平手' in hc:
        value = 0.0
    elif '半球' in hc:
        value = 0.5
        if '一球' in hc:  # 半球/一球
            value = 0.75
        elif '球半' in hc:  # 球半/两球
            value = 1.75
        elif '两球半' in hc:
            value = 2.25
    elif '一球' in hc:
        value = 1.0
        if '球半' in hc:
            value = 1.25
        elif '两球' in hc:
            value = 1.5
    elif '球半' in hc:
        value = 1.5
        if '两球' in hc:
            value = 1.75
    elif '两球' in hc:
        value = 2.0
        if '球半' in hc:
            value = 2.25
        elif '三球' in hc:
            value = 2.5
    elif '两球半' in hc:
        value = 2.5
    elif '三球' in hc:
        value = 3.0
    
    # 如果是受让（客队让球），取负值
    if is_received:
        value = -value
    
    return value


def clean_odds(value):
    """清理赔率值"""
    if pd.isna(value) or value == '' or value == '待采集':
        return None
    
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def import_data():
    """从Excel导入数据"""
    if not os.path.exists(EXCEL_PATH):
        print(f"[X] Excel file not found: {EXCEL_PATH}")
        return False
    
    print(f"Reading Excel file: {EXCEL_PATH}")
    df = pd.read_excel(EXCEL_PATH)
    print(f"Total records: {len(df)}")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    success_count = 0
    skip_count = 0
    error_count = 0
    
    for idx, row in df.iterrows():
        try:
            # 解析基本信息
            season = str(row.get('赛季', '')).strip()
            round_num = int(row.get('轮次', 0))
            match_date = str(row.get('比赛日期', '')).strip()
            match_time = str(row.get('开赛时间', '')).strip()
            home_team = str(row.get('主队', '')).strip()
            away_team = str(row.get('客队', '')).strip()
            home_team_en = str(row.get('主队(英)', '')).strip() if pd.notna(row.get('主队(英)')) else None
            away_team_en = str(row.get('客队(英)', '')).strip() if pd.notna(row.get('客队(英)')) else None
            
            # 解析比分
            full_score = row.get('全场比分', '')
            ht_score = row.get('半场比分', '')
            score_home, score_away = parse_score(full_score)
            ht_home, ht_away = parse_score(ht_score)
            score_status = str(row.get('比分校验', '')).strip()
            
            # 解析欧赔初赔
            eu_initial_home = clean_odds(row.get('欧初_胜'))
            eu_initial_draw = clean_odds(row.get('欧初_平'))
            eu_initial_away = clean_odds(row.get('欧初_负'))
            
            # 解析欧赔终赔
            eu_final_home = clean_odds(row.get('欧终_胜'))
            eu_final_draw = clean_odds(row.get('欧终_平'))
            eu_final_away = clean_odds(row.get('欧终_负'))
            eu_bookmaker = str(row.get('欧赔_公司', '')).strip() if pd.notna(row.get('欧赔_公司')) else None
            
            # 解析亚盘初盘
            ah_initial_handicap = parse_handicap(row.get('澳初_盘口'))
            ah_initial_home_odds = clean_odds(row.get('澳初_上盘水'))
            ah_initial_away_odds = clean_odds(row.get('澳初_下盘水'))
            ah_initial_time = str(row.get('澳初_时间', '')).strip() if pd.notna(row.get('澳初_时间')) else None
            
            # 解析亚盘终盘
            ah_final_handicap = parse_handicap(row.get('澳终_盘口'))
            ah_final_home_odds = clean_odds(row.get('澳终_上盘水'))
            ah_final_away_odds = clean_odds(row.get('澳终_下盘水'))
            ah_source = str(row.get('亚盘来源', '')).strip() if pd.notna(row.get('亚盘来源')) else None
            
            # 解析竞彩赔率
            jc_initial_had = str(row.get('竞彩_初赔(胜平负)', '')).strip() if pd.notna(row.get('竞彩_初赔(胜平负)')) else None
            jc_final_had = str(row.get('竞彩_终赔(胜平负)', '')).strip() if pd.notna(row.get('竞彩_终赔(胜平负)')) else None
            jc_initial_hhad = str(row.get('竞彩_初赔(让球胜负平)', '')).strip() if pd.notna(row.get('竞彩_初赔(让球胜负平)')) else None
            jc_final_hhad = str(row.get('竞彩_终赔(让球胜负平)', '')).strip() if pd.notna(row.get('竞彩_终赔(让球胜负平)')) else None
            
            # 兼容历史规律模块：使用初赔数据填充标准字段
            # 欧赔标准字段 = 欧赔初赔
            odd_home = eu_initial_home
            odd_draw = eu_initial_draw
            odd_away = eu_initial_away
            # 亚盘标准字段 = 解析亚盘初盘数值
            ah_handicap = parse_handicap_value(ah_initial_handicap)
            ah_home_odds = ah_initial_home_odds
            ah_away_odds = ah_initial_away_odds
            
            # 计算半场结果 (H/D/A格式)
            ht_result = None
            if ht_home is not None and ht_away is not None:
                if ht_home > ht_away:
                    ht_result = 'H'
                elif ht_home < ht_away:
                    ht_result = 'A'
                else:
                    ht_result = 'D'
            
            # 插入数据
            cursor.execute("""
                INSERT INTO matches (
                    league_code, season, round_num, match_date, match_time,
                    home_team, away_team, home_team_en, away_team_en,
                    score_home, score_away, ht_score_home, ht_score_away, ht_result, score_status,
                    eu_initial_home, eu_initial_draw, eu_initial_away,
                    eu_final_home, eu_final_draw, eu_final_away, eu_bookmaker,
                    ah_initial_handicap, ah_initial_home_odds, ah_initial_away_odds, ah_initial_time,
                    ah_final_handicap, ah_final_home_odds, ah_final_away_odds, ah_source,
                    jc_initial_had, jc_final_had, jc_initial_hhad, jc_final_hhad,
                    odd_home, odd_draw, odd_away, ah_handicap, ah_home_odds, ah_away_odds,
                    source_row
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                'NL1', season, round_num, match_date, match_time,
                home_team, away_team, home_team_en, away_team_en,
                score_home, score_away, ht_home, ht_away, ht_result, score_status,
                eu_initial_home, eu_initial_draw, eu_initial_away,
                eu_final_home, eu_final_draw, eu_final_away, eu_bookmaker,
                ah_initial_handicap, ah_initial_home_odds, ah_initial_away_odds, ah_initial_time,
                ah_final_handicap, ah_final_home_odds, ah_final_away_odds, ah_source,
                jc_initial_had, jc_final_had, jc_initial_hhad, jc_final_hhad,
                odd_home, odd_draw, odd_away, ah_handicap, ah_home_odds, ah_away_odds,
                idx + 1
            ))
            
            success_count += 1
            
        except Exception as e:
            error_count += 1
            if error_count <= 5:
                print(f"  警告: 第{idx+1}行数据处理失败: {e}")
    
    conn.commit()
    conn.close()
    
    print(f"\n导入完成:")
    print(f"  >> Success: {success_count} records")
    print(f"  >> Failed: {error_count} records")
    
    return True


def show_summary():
    """显示数据摘要"""
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    if not os.path.exists(DB_PATH):
        print("Database not found")
        return
    
    conn = sqlite3.connect(DB_PATH)
    
    # 总览
    df = pd.read_sql("SELECT * FROM matches", conn)
    print(f"\n[REPORT] Eredivisie Data Summary")
    print(f"{'='*60}")
    print(f"Total records: {len(df)}")
    
    # 赛季分布
    print(f"\nSeason distribution:")
    season_counts = df['season'].value_counts().sort_index()
    for season, count in season_counts.items():
        print(f"  {season}: {count} 场")
    
    # 赔率数据覆盖
    print(f"\nOdds data coverage:")
    print(f"  EU initial odds: {df[['eu_initial_home', 'eu_initial_draw', 'eu_initial_away']].dropna().shape[0]}/{len(df)}")
    print(f"  EU final odds: {df[['eu_final_home', 'eu_final_draw', 'eu_final_away']].dropna().shape[0]}/{len(df)}")
    print(f"  AH initial: {df[['ah_initial_handicap', 'ah_initial_home_odds', 'ah_initial_away_odds']].dropna().shape[0]}/{len(df)}")
    print(f"  AH final: {df[['ah_final_handicap', 'ah_final_home_odds', 'ah_final_away_odds']].dropna().shape[0]}/{len(df)}")
    
    scored = df[df['score_home'].notna()]
    print(f"\nScore data:")
    print(f"  With scores: {len(scored)}/{len(df)}")
    
    print(f"\nSample data (first 3):")
    sample = df.head(3)[['season', 'round_num', 'match_date', 'home_team', 'away_team', 
                          'score_home', 'score_away', 'eu_initial_home', 'eu_final_home',
                          'ah_initial_handicap', 'ah_final_handicap']]
    print(sample.to_string())
    
    conn.close()


def main():
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    
    print(f"{'='*60}")
    print("Eredivisie Data Import Tool v2.0")
    print(f"{'='*60}")
    print(f"Excel file: {EXCEL_PATH}")
    print(f"Target DB: {DB_PATH}")
    print()
    
    # Step 1: Create database
    print("Step 1: Create database structure...")
    create_database()
    
    # Step 2: Import data
    print("\nStep 2: Import Excel data...")
    if not import_data():
        print("Import failed!")
        return
    
    print(f"\nStep 3: Data validation...")
    show_summary()
    
    print(f"\n{'='*60}")
    print("Import completed!")
    print(f"{'='*60}")


if __name__ == '__main__':
    main()
