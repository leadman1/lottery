"""
芬超历史数据导入脚本
将芬超_数据总表_2020-2026.xlsx 导入到历史规律系统
"""
import sqlite3
import os

DB_DIR = r"e:\AI编程\彩票系统V1.0（qoder）\database\芬超"
DB_PATH = os.path.join(DB_DIR, "vls.db")

def create_vls_database():
    """创建芬超数据库和表 - 包含所有必需字段"""
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('DROP TABLE IF EXISTS matches')
    cursor.execute('DROP TABLE IF EXISTS leagues')
    
    cursor.execute('''
        CREATE TABLE matches (
            match_id INTEGER PRIMARY KEY AUTOINCREMENT,
            
            -- 基础信息
            season TEXT,
            stage_type TEXT,
            stage TEXT,
            group_name TEXT,
            round_num TEXT,
            two_leg_total TEXT,
            match_date TEXT,
            match_time TEXT,
            home_team TEXT,
            away_team TEXT,
            home_team_en TEXT,
            away_team_en TEXT,
            
            -- 比分
            score_full TEXT,
            score_half TEXT,
            score_check TEXT,
            source_check TEXT,
            score_home INTEGER,
            score_away INTEGER,
            
            -- 澳盘初盘
            au_start_handicap TEXT,
            au_start_home_odds REAL,
            au_start_away_odds REAL,
            au_start_time TEXT,
            
            -- 澳盘终盘
            au_end_handicap TEXT,
            au_end_home_odds REAL,
            au_end_away_odds REAL,
            
            -- 欧赔
            eu_company TEXT,
            eu_start_home REAL,
            eu_start_draw REAL,
            eu_start_away REAL,
            eu_end_home REAL,
            eu_end_draw REAL,
            eu_end_away REAL,
            
            -- 竞彩
            jc_start_odds TEXT,
            jc_end_odds TEXT,
            jc_start_handicap_odds TEXT,
            jc_end_handicap_odds TEXT,
            
            -- 兼容字段 (历史规律模块必需)
            odd_home REAL,
            odd_draw REAL,
            odd_away REAL,
            ah_handicap REAL,
            ah_home_odds REAL,
            ah_away_odds REAL,
            ht_result TEXT,
            p_over_25 INTEGER,
            p_under_25 INTEGER,
            
            -- 额外占位
            extra_field1 TEXT,
            extra_field2 TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE leagues (
            id TEXT PRIMARY KEY,
            full_name TEXT,
            short_name TEXT,
            country TEXT,
            league_type TEXT,
            db_version TEXT
        )
    ''')
    
    cursor.execute('''
        INSERT INTO leagues VALUES ('VLS', '芬兰超级联赛', '芬超', '芬兰', '联赛', '2020-2026')
    ''')
    
    cursor.execute('CREATE INDEX idx_season ON matches(season)')
    
    conn.commit()
    return conn

def safe_float(val):
    if val is None or val == '' or val == '待采集':
        return None
    try:
        return float(val)
    except:
        return None

def parse_score(score_str):
    """解析比分"""
    if not score_str or score_str in ['待采集', '']:
        return None, None
    try:
        parts = str(score_str).split('-')
        return int(parts[0].strip()), int(parts[1].strip())
    except:
        return None, None

def calculate_ht_result(ht_str):
    """计算半场结果"""
    if not ht_str:
        return None
    ht_home, ht_away = parse_score(ht_str)
    if ht_home is None:
        return None
    if ht_home > ht_away:
        return 'H'
    elif ht_home < ht_away:
        return 'A'
    else:
        return 'D'

def parse_handicap(handicap_str):
    """解析亚盘盘口为数值"""
    if not handicap_str or handicap_str in ['待采集', '']:
        return None
    mapping = {
        '平手': 0,
        '平/半球': 0.25, '平手/半球': 0.25,
        '半球': 0.5, '半球/一球': 0.75, '一球': 1,
        '一球/球半': 1.25, '球半': 1.5, '球半/两球': 1.75,
        '两球': 2, '两球/两球半': 2.25, '两球半': 2.5,
        '两球半/三球': 2.75, '三球': 3
    }
    hs = str(handicap_str).strip()
    if hs.startswith('受让'):
        hs = hs[2:]
        return -mapping.get(hs, None)
    return mapping.get(hs, None)

def import_from_excel(excel_path, conn):
    import openpyxl
    
    wb = openpyxl.load_workbook(excel_path, data_only=True)
    ws = wb.active
    
    cursor = conn.cursor()
    count = 0
    eu_count = 0
    au_count = 0
    
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row[0]:
            continue
        
        try:
            # 欧赔初赔 (列20-22) 和 终赔 (列23-25)
            eu_start_home = safe_float(row[20])
            eu_start_draw = safe_float(row[21])
            eu_start_away = safe_float(row[22])
            eu_end_home = safe_float(row[23])
            eu_end_draw = safe_float(row[24])
            eu_end_away = safe_float(row[25])
            
            # 解析比分 (列8=全场比分)
            score_home, score_away = parse_score(row[8])
            
            # 半场结果 (列9=半场比分)
            ht_result = calculate_ht_result(row[9])
            
            # 亚盘数值 - 使用澳初盘口 (列12-14)
            ah_handicap = parse_handicap(row[12])
            ah_home_odds = safe_float(row[13])
            ah_away_odds = safe_float(row[14])
            
            # 大小球
            total_goals = (score_home or 0) + (score_away or 0)
            p_over_25 = 1 if total_goals > 2.5 else 0 if score_home is not None else None
            p_under_25 = 1 if total_goals < 2.5 else 0 if score_home is not None else None
            
            if eu_start_home is not None:
                eu_count += 1
            if ah_handicap is not None:
                au_count += 1
            
            values = (
                # 基础信息
                str(row[0])[:4] if row[0] else None,  # season
                row[1], row[2], row[3], row[4], row[5],  # stage_type, stage, group_name, round_num, two_leg_total
                str(row[2])[:10] if row[2] else None,  # match_date (列2=比赛日期)
                str(row[3]) if row[3] else None,  # match_time (列3=开赛时间)
                row[4], row[5], row[6], row[7],  # home_team(4), away_team(5), home_team_en(6), away_team_en(7)
                # 比分
                row[8], row[9], row[10], row[11],  # score_full, score_half, score_check, source_check
                score_home, score_away,
                # 澳盘初盘 (列12-15)
                row[12], safe_float(row[13]), safe_float(row[14]),
                str(row[15])[:16] if row[15] else None,
                # 澳盘终盘 (列16-18)
                row[16], safe_float(row[17]), safe_float(row[18]),
                # 欧赔 (列19-25)
                row[19], eu_start_home, eu_start_draw, eu_start_away,
                eu_end_home, eu_end_draw, eu_end_away,
                # 竞彩 (列26-29)
                row[26], row[27], row[28], row[29],
                # 兼容字段
                eu_start_home, eu_start_draw, eu_start_away,
                ah_handicap, ah_home_odds, ah_away_odds,
                ht_result, p_over_25, p_under_25,
                # 占位
                None, None
            )
            
            placeholders = ', '.join(['?'] * len(values))
            cursor.execute(f'INSERT INTO matches VALUES (NULL, {placeholders})', values)
            
            count += 1
            
            if count % 200 == 0:
                print(f"已导入 {count} 条...")
                
        except Exception as e:
            print(f"第{count+2}行失败: {e}")
            continue
    
    conn.commit()
    return count, eu_count, au_count

def main():
    excel_path = r"C:\Users\Administrator\WorkBuddy\20260524112247\芬超_数据总表_2020-2026.xlsx"
    
    print("=" * 60)
    print("  芬超历史数据导入工具")
    print("=" * 60)
    
    print("\n[1] 创建数据库...")
    conn = create_vls_database()
    
    print("\n[2] 导入数据...")
    count, eu_count, au_count = import_from_excel(excel_path, conn)
    
    print(f"\n[3] 导入完成!")
    print(f"    总记录数: {count}")
    print(f"    有欧赔数据: {eu_count}")
    print(f"    有亚盘数据: {au_count}")
    
    # 验证
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM matches WHERE score_home IS NOT NULL")
    print(f"    有比分: {cursor.fetchone()[0]}")
    
    conn.close()
    print(f"\n数据库: {DB_PATH}")

if __name__ == "__main__":
    main()
