# -*- coding: utf-8 -*-
"""
导入巴西甲和巴西杯历史数据到数据库
数据来源: 巴西甲_数据总表_2020-2026.xlsx, 巴西杯_数据总表_2020-2026.xlsx
"""
import pandas as pd
import sqlite3
import os
import sys
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8')

# 路径配置
DATA_PATH = r'c:\Users\Administrator\WorkBuddy\20260524112247'
DB_BASE_PATH = r'e:\AI编程\彩票系统V1.0（qoder）\database'


def create_database(db_path):
    """创建数据库表结构（兼容现有数据库）"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 创建matches表（简化版，兼容现有结构）
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS matches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            match_date TEXT,
            season TEXT,
            home_team TEXT,
            away_team TEXT,
            score_home INTEGER,
            score_away INTEGER,
            ht_result TEXT,
            ah_handicap REAL,
            ah_home_odds REAL,
            ah_away_odds REAL,
            odd_home REAL,
            odd_draw REAL,
            odd_away REAL,
            p_over_25 REAL,
            p_under_25 REAL
        )
    ''')
    
    # 添加可能缺失的列
    for col in ['ht_result', 'ah_handicap', 'ah_home_odds', 'ah_away_odds', 
                'odd_home', 'odd_draw', 'odd_away', 'p_over_25', 'p_under_25']:
        try:
            cursor.execute(f'ALTER TABLE matches ADD COLUMN {col} REAL')
        except:
            pass
    
    # 创建索引
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_season ON matches(season)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_date ON matches(match_date)')
    
    conn.commit()
    return conn


def parse_score(score_str):
    """解析比分字符串"""
    if pd.isna(score_str) or score_str == '待采集' or str(score_str).strip() == '':
        return None, None
    try:
        parts = str(score_str).split('-')
        if len(parts) == 2:
            return int(parts[0]), int(parts[1])
    except:
        pass
    return None, None


def parse_half_score(score_str):
    """解析半场比分"""
    if pd.isna(score_str) or score_str == '待采集' or str(score_str).strip() == '':
        return None, None
    try:
        parts = str(score_str).split('-')
        if len(parts) == 2:
            return int(parts[0]), int(parts[1])
    except:
        pass
    return None, None


def parse_handicap(hc_str):
    """解析亚盘盘口，转换为数值
    正数=主队让球（主队强），负数=主队受让（客队强）
    """
    if pd.isna(hc_str) or hc_str == '待采集' or str(hc_str).strip() == '':
        return None
    try:
        hc = str(hc_str)
        
        # 判断是主队让球还是主队受让
        is_receive = '受' in hc  # 主队受让
        
        # 提取盘口数值
        if '两球' in hc:
            base = 2.0
        elif '球半' in hc:
            base = 1.5
        elif '一球' in hc:
            base = 1.0
        elif '半球' in hc:
            base = 0.5
        elif '平手' in hc:
            base = 0.0
        else:
            base = 0.0
        
        # 复合盘口取平均值
        if '/' in hc:
            if '半球/一球' in hc:
                value = 0.75
            elif '一球/球半' in hc:
                value = 1.25
            elif '球半/两球' in hc:
                value = 1.75
            elif '平手/半球' in hc:
                value = 0.25
            elif '受让半球/一球' in hc or '受让一球/球半' in hc:
                value = base
            else:
                value = base
        else:
            value = base
        
        # 如果是主队受让（客队强），返回负数
        if is_receive:
            value = -value
        
        return value
    except:
        return None


def extract_season_year(date_str):
    """从日期字符串提取赛季年份（巴西联赛通常4-12月进行）"""
    try:
        if pd.isna(date_str):
            return None
        date_str = str(date_str).strip()
        if '-' in date_str:
            year = int(date_str.split('-')[0])
            # 如果日期在1-3月，说明是上赛季的比赛
            month = int(date_str.split('-')[1]) if len(date_str.split('-')) > 1 else 1
            if month <= 3:
                return str(year - 1)
            return str(year)
        return None
    except:
        return None


def import_league_data(df, conn, league_name):
    """导入巴西联赛数据"""
    cursor = conn.cursor()
    
    # 先删除旧数据
    seasons_to_update = ['2019', '2020', '2021', '2022', '2023', '2024', '2025', '2026']
    for season in seasons_to_update:
        cursor.execute('DELETE FROM matches WHERE season = ?', (season,))
    
    # 转换数据
    records = []
    for _, row in df.iterrows():
        # 解析比分
        score_home, score_away = parse_score(row.get('全场比分', ''))
        ht_home, ht_away = parse_half_score(row.get('半场比分', ''))
        
        # 解析盘口（使用澳初盘口）
        ah_handicap = parse_handicap(row.get('澳初_盘口', ''))
        
        # 解析欧赔（立博初赔）
        try:
            odd_home = float(row['欧初_胜']) if pd.notna(row.get('欧初_胜')) and str(row.get('欧初_胜', '')).strip() != '' else None
        except:
            odd_home = None
        try:
            odd_draw = float(row['欧初_平']) if pd.notna(row.get('欧初_平')) and str(row.get('欧初_平', '')).strip() != '' else None
        except:
            odd_draw = None
        try:
            odd_away = float(row['欧初_负']) if pd.notna(row.get('欧初_负')) and str(row.get('欧初_负', '')).strip() != '' else None
        except:
            odd_away = None
        
        # 解析亚盘赔率（澳初上盘水/下盘水）
        try:
            ah_home = float(row['澳初_上盘水']) if pd.notna(row.get('澳初_上盘水')) and str(row.get('澳初_上盘水', '')).strip() != '' else None
        except:
            ah_home = None
        try:
            ah_away = float(row['澳初_下盘水']) if pd.notna(row.get('澳初_下盘水')) and str(row.get('澳初_下盘水', '')).strip() != '' else None
        except:
            ah_away = None
        
        # 从日期提取赛季
        season = extract_season_year(row.get('比赛日期', ''))
        
        # 解析半场结果
        ht_result = None
        if ht_home is not None and ht_away is not None:
            if ht_home > ht_away:
                ht_result = 'H'
            elif ht_home < ht_away:
                ht_result = 'A'
            else:
                ht_result = 'D'
        
        records.append((
            str(row.get('比赛日期', '')).strip() if pd.notna(row.get('比赛日期')) else None,
            season,
            str(row.get('主队', '')).strip() if pd.notna(row.get('主队')) else None,
            str(row.get('客队', '')).strip() if pd.notna(row.get('客队')) else None,
            score_home,
            score_away,
            ht_result,
            ah_handicap,
            ah_home,
            ah_away,
            odd_home,
            odd_draw,
            odd_away,
            None,  # p_over_25
            None,  # p_under_25
        ))
    
    # 批量插入
    cursor.executemany('''
        INSERT INTO matches (
            match_date, season, home_team, away_team,
            score_home, score_away, ht_result,
            ah_handicap, ah_home_odds, ah_away_odds,
            odd_home, odd_draw, odd_away, p_over_25, p_under_25
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', records)
    
    conn.commit()
    return len(records)


def show_sample_data(df, league_name):
    """显示数据样本"""
    print(f"\n{league_name} - 列名列表:")
    print(list(df.columns))
    print(f"\n{league_name} - 总行数: {len(df)}")
    print(f"\n{league_name} - 前3行数据:")
    print(df.head(3).to_string())
    
    # 显示赛季分布（根据赛季字段或日期推断）
    print(f"\n{league_name} - 赛季分布（从日期推断）:")
    seasons = []
    for _, row in df.iterrows():
        s = extract_season_year(row.get('比赛日期', ''))
        if s:
            seasons.append(s)
    from collections import Counter
    season_counts = Counter(seasons)
    for season, count in sorted(season_counts.items()):
        print(f"  {season}-{int(season)+1}: {count} 场")


def import_single_league(xlsx_file, db_folder, league_name):
    """导入单个联赛数据"""
    print('='*50)
    print(f'{league_name}历史数据导入')
    print('='*50)
    
    # 尝试读取xlsx文件
    xlsx_path = os.path.join(DATA_PATH, xlsx_file)
    if not os.path.exists(xlsx_path):
        # 尝试csv文件
        csv_path = os.path.join(DATA_PATH, xlsx_file.replace('.xlsx', '.csv'))
        if not os.path.exists(csv_path):
            print(f'错误: 文件不存在 - {xlsx_path}')
            print('请确认文件路径是否正确')
            return 0
        
        print(f'\n读取文件: {csv_path}')
        df = pd.read_csv(csv_path, encoding='utf-8-sig')
    else:
        print(f'\n读取文件: {xlsx_path}')
        df = pd.read_excel(xlsx_path)
    
    print(f'原始数据: {len(df)} 行')
    
    # 显示数据样本
    show_sample_data(df, league_name)
    
    # 数据库路径
    db_path = os.path.join(DB_BASE_PATH, db_folder, 'history.db')
    
    # 创建目录（如果不存在）
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    # 创建或连接数据库
    print(f'\n更新数据库: {db_path}')
    conn = create_database(db_path)
    
    # 导入数据
    count = import_league_data(df, conn, league_name)
    print(f'成功更新: {count} 场比赛')
    
    # 验证数据
    cursor = conn.cursor()
    
    # 显示赛季分布
    cursor.execute('SELECT season, COUNT(*) as cnt FROM matches GROUP BY season ORDER BY season')
    print(f'\n{league_name}各赛季数据量:')
    for row in cursor.fetchall():
        if row[0]:
            print(f'  {row[0]}-{int(row[0])+1}: {row[1]} 场')
    
    # 验证比分数据
    cursor.execute('SELECT COUNT(*) FROM matches WHERE score_home IS NOT NULL')
    with_score = cursor.fetchone()[0]
    print(f'\n有全场比分的比赛: {with_score} 场')
    
    # 验证赔率数据
    cursor.execute('SELECT COUNT(*) FROM matches WHERE odd_home IS NOT NULL')
    with_odds = cursor.fetchone()[0]
    print(f'有赔率数据的比赛: {with_odds} 场')
    
    # 总比赛数
    cursor.execute('SELECT COUNT(*) FROM matches')
    total = cursor.fetchone()[0]
    print(f'数据库总比赛数: {total} 场')
    
    conn.close()
    
    return total


def main():
    print('='*60)
    print('巴西甲和巴西杯历史数据导入')
    print('='*60)
    
    total_seriea = import_single_league('巴西甲_数据总表_2020-2026.xlsx', '巴西甲', '巴西甲(Serie A)')
    print('\n')
    total_cup = import_single_league('巴西杯_数据总表_2020-2026.xlsx', '巴西杯', '巴西杯(Copa do Brasil)')
    
    print('\n' + '='*60)
    print('导入完成!')
    print(f'- 巴西甲: {total_seriea} 场比赛')
    print(f'- 巴西杯: {total_cup} 场比赛')
    print('请重启后端服务使数据生效。')
    print('='*60)


if __name__ == '__main__':
    main()
