# -*- coding: utf-8 -*-
"""
批量导入意甲、英超、英冠历史数据到数据库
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

# 联赛配置
LEAGUES = [
    {
        'code': 'serie_a',
        'name': 'Serie A',
        'chinese_name': '意甲',
        'full_name': '意大利足球甲级联赛',
        'country': 'Italy',
        'folder': '意甲',
        'file': '意甲_数据总表_2020-2027.csv'
    },
    {
        'code': 'premier_league',
        'name': 'Premier League',
        'chinese_name': '英超',
        'full_name': '英格兰足球超级联赛',
        'country': 'England',
        'folder': '英超',
        'file': '英超_数据总表_2020-2027.csv'
    },
    {
        'code': 'championship',
        'name': 'Championship',
        'chinese_name': '英冠',
        'full_name': '英格兰足球冠军联赛',
        'country': 'England',
        'folder': '英冠',
        'file': '英冠_数据总表_2020-2027.csv'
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


def import_league_data(df, conn):
    """导入数据"""
    cursor = conn.cursor()
    cursor.execute('DELETE FROM matches')
    
    records = []
    for _, row in df.iterrows():
        score_home, score_away = parse_score(row.get('全场比分', ''))
        ht_home, ht_away = parse_half_score(row.get('半场比分', ''))
        ah_handicap = parse_handicap(row.get('澳初_盘口', ''))
        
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
        
        try:
            ah_home = float(row['澳初_上盘水']) if pd.notna(row.get('澳初_上盘水')) and str(row.get('澳初_上盘水', '')).strip() != '' else None
        except:
            ah_home = None
        try:
            ah_away = float(row['澳初_下盘水']) if pd.notna(row.get('澳初_下盘水')) and str(row.get('澳初_下盘水', '')).strip() != '' else None
        except:
            ah_away = None
        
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
            str(row.get('赛季', '')).strip(),
            str(row.get('主队', '')).strip() if pd.notna(row.get('主队')) else None,
            str(row.get('客队', '')).strip() if pd.notna(row.get('客队')) else None,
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
    print('='*50)
    print('批量导入三大联赛历史数据')
    print('='*50)
    
    results = []
    
    for league in LEAGUES:
        print(f'\n--- 导入 {league["chinese_name"]} ---')
        
        excel_path = os.path.join(DATA_PATH, league['file'])
        if not os.path.exists(excel_path):
            print(f'文件不存在: {excel_path}')
            continue
        
        df = pd.read_csv(excel_path)
        print(f'原始数据: {len(df)} 行')
        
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
        
        print(f'成功导入: {count} 场 (有比分: {with_score}, 有赔率: {with_odds})')
        results.append((league['chinese_name'], with_score))
    
    print('\n' + '='*50)
    print('导入完成!')
    print('\n导入结果汇总:')
    for name, count in results:
        print(f'  {name}: {count} 场')
    print('请重启后端服务使数据生效。')


if __name__ == '__main__':
    main()
