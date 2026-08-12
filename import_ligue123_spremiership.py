# -*- coding: utf-8 -*-
"""
批量导入法乙、苏超、西甲、德甲历史数据到历史规律系统
"""
import pandas as pd
import sqlite3
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

# 路径配置
DATA_PATH = r'c:\Users\Administrator\WorkBuddy\20260524112247'
DB_BASE_PATH = r'e:\AI编程\彩票系统V1.0（qoder）\database'

# 联赛配置
LEAGUES = [
    {
        'code': 'ligue_2',
        'name': 'Ligue 2',
        'chinese_name': '法乙',
        'full_name': '法国足球乙级联赛',
        'country': 'France',
        'folder': '法乙',
        'file': '法乙_数据总表_2020-2027.xlsx'
    },
    {
        'code': 'scottish_premiership',
        'name': 'Scottish Premiership',
        'chinese_name': '苏超',
        'full_name': '苏格兰足球超级联赛',
        'country': 'Scotland',
        'folder': '苏超',
        'file': '苏超_数据总表_2020-2027.xlsx'
    },
    {
        'code': 'la_liga',
        'name': 'La Liga',
        'chinese_name': '西甲',
        'full_name': '西班牙足球甲级联赛',
        'country': 'Spain',
        'folder': '西甲',
        'file': '西甲_数据总表_2020-2027.xlsx'
    },
    {
        'code': 'bundesliga',
        'name': 'Bundesliga',
        'chinese_name': '德甲',
        'full_name': '德国足球甲级联赛',
        'country': 'Germany',
        'folder': '德甲',
        'file': '德甲_数据总表_2020-2027.xlsx'
    }
]


def create_database(db_path):
    """创建数据库表结构"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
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
    
    for col in ['ht_result', 'ah_handicap', 'ah_home_odds', 'ah_away_odds', 
                'odd_home', 'odd_draw', 'odd_away', 'p_over_25', 'p_under_25']:
        try:
            cursor.execute(f'ALTER TABLE matches ADD COLUMN {col} REAL')
        except:
            pass
    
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
    """解析亚盘盘口"""
    if pd.isna(hc_str) or hc_str == '待采集' or str(hc_str).strip() == '':
        return None
    try:
        hc = str(hc_str)
        is_receive = '受' in hc
        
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
        
        if '/' in hc:
            if '半球/一球' in hc:
                value = 0.75
            elif '一球/球半' in hc:
                value = 1.25
            elif '球半/两球' in hc:
                value = 1.75
            elif '平手/半球' in hc:
                value = 0.25
            else:
                value = base
        else:
            value = base
        
        if is_receive:
            value = -value
        
        return value
    except:
        return None


def get_column_name(df, possible_names):
    """从DataFrame中获取可能的列名"""
    for name in possible_names:
        if name in df.columns:
            return name
    # 尝试模糊匹配
    for col in df.columns:
        for name in possible_names:
            if name in str(col):
                return col
    return None


def import_league_data(df, conn):
    """导入数据"""
    cursor = conn.cursor()
    cursor.execute('DELETE FROM matches')
    
    # 获取列名映射
    col_date = get_column_name(df, ['比赛日期', '日期', 'date'])
    col_season = get_column_name(df, ['赛季', '赛季/轮次', 'season'])
    col_home = get_column_name(df, ['主队', '主队名称', 'home_team', 'Home'])
    col_away = get_column_name(df, ['客队', '客队名称', 'away_team', 'Away'])
    col_full_score = get_column_name(df, ['全场比分', '比分', 'score'])
    col_half_score = get_column_name(df, ['半场比分', '半场', 'half'])
    col_ah_handicap = get_column_name(df, ['澳初_盘口', '亚盘', '盘口', 'handicap'])
    col_ah_home = get_column_name(df, ['澳初_上盘水', '上盘水', 'home_odds'])
    col_ah_away = get_column_name(df, ['澳初_下盘水', '下盘水', 'away_odds'])
    col_odd_home = get_column_name(df, ['欧初_胜', '胜', 'odd_home', 'Home Odds'])
    col_odd_draw = get_column_name(df, ['欧初_平', '平', 'odd_draw', 'Draw Odds'])
    col_odd_away = get_column_name(df, ['欧初_负', '负', 'odd_away', 'Away Odds'])
    
    print(f"  检测到的列: 日期={col_date}, 赛季={col_season}, 主队={col_home}, 客队={col_away}")
    print(f"  全场比分={col_full_score}, 半场={col_half_score}, 亚盘={col_ah_handicap}")
    print(f"  欧赔: 胜={col_odd_home}, 平={col_odd_draw}, 负={col_odd_away}")
    
    records = []
    for _, row in df.iterrows():
        score_home, score_away = parse_score(row.get(col_full_score, ''))
        ht_home, ht_away = parse_half_score(row.get(col_half_score, ''))
        ah_handicap = parse_handicap(row.get(col_ah_handicap, ''))
        
        # 欧赔
        try:
            odd_home = float(row[col_odd_home]) if col_odd_home and pd.notna(row.get(col_odd_home)) and str(row.get(col_odd_home, '')).strip() != '' else None
        except:
            odd_home = None
        try:
            odd_draw = float(row[col_odd_draw]) if col_odd_draw and pd.notna(row.get(col_odd_draw)) and str(row.get(col_odd_draw, '')).strip() != '' else None
        except:
            odd_draw = None
        try:
            odd_away = float(row[col_odd_away]) if col_odd_away and pd.notna(row.get(col_odd_away)) and str(row.get(col_odd_away, '')).strip() != '' else None
        except:
            odd_away = None
        
        # 亚盘赔率
        try:
            ah_home = float(row[col_ah_home]) if col_ah_home and pd.notna(row.get(col_ah_home)) and str(row.get(col_ah_home, '')).strip() != '' else None
        except:
            ah_home = None
        try:
            ah_away = float(row[col_ah_away]) if col_ah_away and pd.notna(row.get(col_ah_away)) and str(row.get(col_ah_away, '')).strip() != '' else None
        except:
            ah_away = None
        
        # 半场结果
        ht_result = None
        if ht_home is not None and ht_away is not None:
            if ht_home > ht_away:
                ht_result = 'H'
            elif ht_home < ht_away:
                ht_result = 'A'
            else:
                ht_result = 'D'
        
        records.append((
            str(row.get(col_date, '')).strip() if col_date and pd.notna(row.get(col_date)) else None,
            str(row.get(col_season, '')).strip() if col_season and pd.notna(row.get(col_season)) else None,
            str(row.get(col_home, '')).strip() if col_home and pd.notna(row.get(col_home)) else None,
            str(row.get(col_away, '')).strip() if col_away and pd.notna(row.get(col_away)) else None,
            score_home, score_away, ht_result,
            ah_handicap, ah_home, ah_away,
            odd_home, odd_draw, odd_away,
            None, None
        ))
    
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


def main():
    print('='*60)
    print('批量导入四大联赛历史数据 (法乙/苏超/西甲/德甲)')
    print('='*60)
    
    results = []
    
    for league in LEAGUES:
        print(f'\n--- 导入 {league["chinese_name"]} ---')
        
        excel_path = os.path.join(DATA_PATH, league['file'])
        if not os.path.exists(excel_path):
            print(f'  文件不存在: {excel_path}')
            continue
        
        try:
            df = pd.read_excel(excel_path, engine='openpyxl')
        except:
            try:
                df = pd.read_excel(excel_path, engine='xlrd')
            except Exception as e:
                print(f'  读取文件失败: {e}')
                continue
        
        print(f'  原始数据: {len(df)} 行')
        print(f'  列名: {list(df.columns)[:10]}...')
        
        folder_path = os.path.join(DB_BASE_PATH, league['folder'])
        os.makedirs(folder_path, exist_ok=True)
        db_path = os.path.join(folder_path, 'history.db')
        
        conn = create_database(db_path)
        count = import_league_data(df, conn)
        
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM matches WHERE score_home IS NOT NULL')
        with_score = cursor.fetchone()[0]
        cursor.execute('SELECT COUNT(*) FROM matches WHERE odd_home IS NOT NULL')
        with_odds = cursor.fetchone()[0]
        conn.close()
        
        print(f'  成功导入: {count} 场 (有比分: {with_score}, 有赔率: {with_odds})')
        results.append((league['chinese_name'], with_score))
    
    print('\n' + '='*60)
    print('导入完成!')
    print('\n导入结果汇总:')
    for name, count in results:
        print(f'  {name}: {count} 场')
    print('\n请重启后端服务使数据生效。')


if __name__ == '__main__':
    main()
