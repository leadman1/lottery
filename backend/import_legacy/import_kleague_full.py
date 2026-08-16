# -*- coding: utf-8 -*-
"""
导入韩K联完整数据到主数据库
包含：基础信息、比分、亚盘（初盘/终盘）、欧赔（初赔/终赔）
"""
import pandas as pd
import sqlite3
import re
import sys
sys.stdout.reconfigure(encoding='utf-8')

print('=' * 60)
print('导入韩K联完整数据')
print('=' * 60)

# 文件路径
EXCEL_PATH = r'c:\Users\Administrator\WorkBuddy\20260524112247\韩K联_数据总表_2020-2026.xlsx'
DB_PATH = 'football_prediction_v2.db'

# 读取Excel
print('\n【1. 读取Excel数据】')
df = pd.read_excel(EXCEL_PATH)
print(f'读取到 {len(df)} 条数据')

# 盘口转换函数（中文盘口转数值）
def parse_handicap(hc_text):
    """将中文盘口转换为数值"""
    if pd.isna(hc_text):
        return None
    
    hc_text = str(hc_text).strip()
    
    # 盘口映射
    handicap_map = {
        '平手': 0,
        '受让平手/半球': -0.25,  # 客队让平手/半球
        '受让半球': -0.5,
        '受让半球/一球': -0.75,
        '受让一球': -1,
        '受让一球/球半': -1.25,
        '受让球半': -1.5,
        '受让球半/两球': -1.75,
        '受让两球': -2,
        '平手/半球': 0.25,
        '半球': 0.5,
        '半球/一球': 0.75,
        '一球': 1,
        '一球/球半': 1.25,
        '球半': 1.5,
        '球半/两球': 1.75,
        '两球': 2,
    }
    
    return handicap_map.get(hc_text, None)

# 解析轮次
def parse_round(round_text):
    """解析轮次"""
    if pd.isna(round_text):
        return None
    match = re.search(r'(\d+)', str(round_text))
    return int(match.group(1)) if match else None

# 解析比分
def parse_score(score_text):
    """解析比分，返回(主队得分, 客队得分)"""
    if pd.isna(score_text):
        return None, None
    try:
        parts = str(score_text).split('-')
        return int(parts[0].strip()), int(parts[1].strip())
    except:
        return None, None

# 判断胜平负
def get_result(home_score, away_score):
    if home_score is None or away_score is None:
        return None
    if home_score > away_score:
        return '主胜'
    elif home_score < away_score:
        return '客胜'
    else:
        return '平局'

# 连接数据库
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

# 2. 修改表结构，添加赔率字段
print('\n【2. 修改表结构】')
new_columns = [
    'half_score TEXT',           # 半场比分
    'ah_initial_handicap REAL',   # 亚盘初盘口
    'ah_initial_home_odds REAL',  # 亚盘初上盘水
    'ah_initial_away_odds REAL',  # 亚盘初下盘水
    'ah_final_handicap REAL',     # 亚盘终盘口
    'ah_final_home_odds REAL',    # 亚盘终上盘水
    'ah_final_away_odds REAL',    # 亚盘终下盘水
    'euro_company TEXT',          # 欧赔公司
    'euro_initial_home REAL',     # 欧赔初胜
    'euro_initial_draw REAL',     # 欧赔初平
    'euro_initial_away REAL',     # 欧赔初负
    'euro_final_home REAL',       # 欧赔终胜
    'euro_final_draw REAL',       # 欧赔终平
    'euro_final_away REAL',       # 欧赔终负
]

for col_def in new_columns:
    col_name = col_def.split()[0]
    try:
        c.execute(f"ALTER TABLE history_kleague ADD COLUMN {col_def}")
        print(f'  ✓ 添加字段: {col_name}')
    except sqlite3.OperationalError as e:
        if 'duplicate column' in str(e).lower():
            print(f'  - 字段已存在: {col_name}')
        else:
            print(f'  ✗ 添加失败 {col_name}: {e}')

conn.commit()

# 3. 清空现有数据
print('\n【3. 清空现有数据】')
c.execute("DELETE FROM history_kleague")
print(f'  已清空所有历史数据')

# 4. 准备ELO初始值（使用默认1500）
INITIAL_ELO = 1500

# 5. 导入数据
print('\n【4. 导入数据】')
insert_count = 0
error_count = 0

for idx, row in df.iterrows():
    try:
        # 解析基本数据
        season = int(row['赛季'])
        round_num = parse_round(row['轮次'])
        match_date = pd.to_datetime(row['比赛日期']).strftime('%Y-%m-%d')
        
        home_team = row['主队']
        away_team = row['客队']
        
        # 解析比分
        home_score, away_score = parse_score(row['全场比分'])
        half_home, half_away = parse_score(row['半场比分'])
        result = get_result(home_score, away_score)
        
        # 解析赔率
        ah_initial_hc = parse_handicap(row['澳初_盘口'])
        ah_initial_home = row['澳初_上盘水'] if pd.notna(row['澳初_上盘水']) else None
        ah_initial_away = row['澳初_下盘水'] if pd.notna(row['澳初_下盘水']) else None
        
        ah_final_hc = parse_handicap(row['澳终_盘口'])
        ah_final_home = row['澳终_上盘水'] if pd.notna(row['澳终_上盘水']) else None
        ah_final_away = row['澳终_下盘水'] if pd.notna(row['澳终_下盘水']) else None
        
        euro_company = row['欧赔_公司'] if pd.notna(row['欧赔_公司']) else None
        euro_initial_home = row['欧初_胜'] if pd.notna(row['欧初_胜']) else None
        euro_initial_draw = row['欧初_平'] if pd.notna(row['欧初_平']) else None
        euro_initial_away = row['欧初_负'] if pd.notna(row['欧初_负']) else None
        euro_final_home = row['欧终_胜'] if pd.notna(row['欧终_胜']) else None
        euro_final_draw = row['欧终_平'] if pd.notna(row['欧终_平']) else None
        euro_final_away = row['欧终_负'] if pd.notna(row['欧终_负']) else None
        
        # 半场比分
        half_score = f"{half_home}-{half_away}" if half_home is not None else None
        
        # 插入数据
        c.execute("""
            INSERT INTO history_kleague (
                season, round_number, match_date, home_team, away_team,
                home_score, away_score, result, half_score,
                ah_initial_handicap, ah_initial_home_odds, ah_initial_away_odds,
                ah_final_handicap, ah_final_home_odds, ah_final_away_odds,
                euro_company, euro_initial_home, euro_initial_draw, euro_initial_away,
                euro_final_home, euro_final_draw, euro_final_away,
                home_elo_before, away_elo_before, home_elo_after, away_elo_after,
                elo_change_home, elo_change_away
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            season, round_num, match_date, home_team, away_team,
            home_score, away_score, result, half_score,
            ah_initial_hc, ah_initial_home, ah_initial_away,
            ah_final_hc, ah_final_home, ah_final_away,
            euro_company, euro_initial_home, euro_initial_draw, euro_initial_away,
            euro_final_home, euro_final_draw, euro_final_away,
            INITIAL_ELO, INITIAL_ELO, None, None, None, None
        ))
        
        insert_count += 1
        
    except Exception as e:
        error_count += 1
        print(f'  错误 [{idx}]: {e}')

conn.commit()
print(f'  成功导入: {insert_count} 条')
print(f'  失败: {error_count} 条')

# 6. 验证
print('\n【5. 验证数据】')
c.execute("SELECT COUNT(*) FROM history_kleague")
print(f'  总记录数: {c.fetchone()[0]}')

c.execute("SELECT COUNT(*) FROM history_kleague WHERE ah_initial_handicap IS NOT NULL")
print(f'  有亚盘数据: {c.fetchone()[0]}')

c.execute("SELECT COUNT(*) FROM history_kleague WHERE euro_initial_home IS NOT NULL")
print(f'  有欧赔数据: {c.fetchone()[0]}')

# 显示示例
print('\n【6. 示例数据】')
c.execute("""
    SELECT season, match_date, home_team, away_team, home_score, away_score,
           ah_initial_handicap, ah_final_handicap,
           euro_initial_home, euro_final_home
    FROM history_kleague 
    WHERE ah_initial_handicap IS NOT NULL
    LIMIT 3
""")
for row in c.fetchall():
    print(f'  {row[0]} {row[1]} {row[2]} vs {row[3]}: {row[4]}-{row[5]}')
    print(f'    亚盘: 初盘{row[6]} → 终盘{row[7]}')
    print(f'    欧赔: 初胜{row[8]} → 终胜{row[9]}')

conn.close()
print('\n导入完成！')
