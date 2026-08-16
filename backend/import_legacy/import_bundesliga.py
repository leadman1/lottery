# -*- coding: utf-8 -*-
"""
导入德甲2025-2026赛季数据到主数据库
"""
import sqlite3
import sys
import re

sys.stdout.reconfigure(encoding='utf-8')

# 源数据库
SOURCE_DB = '..\\database\\德甲\\history.db'
# 目标数据库
TARGET_DB = 'football_prediction_v2.db'
LEAGUE_CODE = 'BUNDESLIGA'
SEASON = '2025-2026'

def extract_round_number(round_name):
    """从轮次名称提取数字"""
    if not round_name:
        return None
    match = re.search(r'第(\d+)', round_name)
    if match:
        return int(match.group(1))
    return None

def import_bundesliga():
    # 连接源数据库
    source_conn = sqlite3.connect(SOURCE_DB)
    source_c = source_conn.cursor()
    
    # 连接目标数据库
    target_conn = sqlite3.connect(TARGET_DB)
    target_c = target_conn.cursor()
    
    print('正在导入德甲 {} 赛季数据...'.format(SEASON))
    
    # 获取源数据
    source_c.execute('''
        SELECT id, match_date, season, home_team, away_team, 
               score_home, score_away, ht_result,
               ah_handicap, ah_home_odds, ah_away_odds,
               odd_home, odd_draw, odd_away
        FROM matches 
        WHERE season = ?
        ORDER BY match_date
    ''', (SEASON,))
    
    matches = source_c.fetchall()
    print('找到 {} 场比赛'.format(len(matches)))
    
    # 解析轮次（德甲按日期分组）
    # 每周比赛日在同一轮
    round_num = 0
    last_date = None
    processed = 0
    
    for match in matches:
        match_id, match_date, season, home_team, away_team, score_home, score_away, ht_result, \
        ah_handicap, ah_home_odds, ah_away_odds, odd_home, odd_draw, odd_away = match
        
        # 提取日期
        if isinstance(match_date, str):
            date_str = match_date[:10]
        else:
            date_str = str(match_date)[:10]
        
        # 检测轮次变化（同一轮比赛日期接近）
        if last_date is None or date_str[:7] != last_date[:7]:
            round_num += 1
        last_date = date_str
        
        # 生成match_id
        new_match_id = '{}_{}'.format(LEAGUE_CODE, match_id)
        
        # 构造赔率数据
        odds_data = None
        if ah_handicap or odd_home:
            odds_obj = {}
            if ah_handicap and ah_home_odds and ah_away_odds:
                odds_obj['ah_initial'] = {
                    'handicap': ah_handicap,
                    'home_odds': ah_home_odds,
                    'away_odds': ah_away_odds
                }
            if odd_home and odd_draw and odd_away:
                odds_obj['euro'] = {
                    'company': 'bundesliga',
                    'initial': {
                        'home': odd_home,
                        'draw': odd_draw,
                        'away': odd_away
                    }
                }
            if odds_obj:
                import json
                odds_data = json.dumps(odds_obj)
        
        # 判断状态
        status = 'finished' if score_home is not None else 'scheduled'
        
        # 插入数据
        try:
            target_c.execute('''
                INSERT OR REPLACE INTO league_match 
                (match_id, league_code, season, round_name, round_number,
                 home_team, away_team, home_score, away_score,
                 match_date, status, odds_data)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                new_match_id, LEAGUE_CODE, season, '第{}轮'.format(round_num), round_num,
                home_team, away_team, score_home, score_away,
                match_date, status, odds_data
            ))
            processed += 1
        except Exception as e:
            print('插入错误: {} - {}'.format(new_match_id, e))
    
    target_conn.commit()
    source_conn.close()
    target_conn.close()
    
    print('导入完成！共处理 {} 场比赛'.format(processed))
    
    # 验证
    verify_conn = sqlite3.connect(TARGET_DB)
    verify_c = verify_conn.cursor()
    verify_c.execute('SELECT COUNT(*) FROM league_match WHERE league_code=?', (LEAGUE_CODE,))
    count = verify_c.fetchone()[0]
    print('league_match表中德甲数据: {} 条'.format(count))
    
    # 查看轮次分布
    verify_c.execute('''
        SELECT round_name, COUNT(*) as cnt
        FROM league_match WHERE league_code=?
        GROUP BY round_name
        ORDER BY round_number
    ''', (LEAGUE_CODE,))
    print('\n轮次分布:')
    for row in verify_c.fetchall():
        print('  {}: {}场'.format(row[0], row[1]))
    
    verify_conn.close()

if __name__ == '__main__':
    import_bundesliga()
