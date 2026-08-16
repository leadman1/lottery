# -*- coding: utf-8 -*-
"""
重新导入德甲数据，按正确的轮次逻辑
"""
import sqlite3
import json
import sys
from collections import defaultdict

sys.stdout.reconfigure(encoding='utf-8')

SOURCE_DB = '..\\database\\德甲\\history.db'
TARGET_DB = 'football_prediction_v2.db'
LEAGUE_CODE = 'BUNDESLIGA'
SEASON = '2025-2026'

def import_bundesliga_fixed():
    # 连接数据库
    source_conn = sqlite3.connect(SOURCE_DB)
    source_c = source_conn.cursor()
    target_conn = sqlite3.connect(TARGET_DB)
    target_c = target_conn.cursor()
    
    print('正在导入德甲 {} ...'.format(SEASON))
    
    # 获取所有比赛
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
    
    # 按日期分组
    date_matches = defaultdict(list)
    for m in matches:
        match_date = str(m[1])[:10] if m[1] else ''
        date_matches[match_date].append(m)
    
    # 按日期排序分配轮次
    sorted_dates = sorted(date_matches.keys())
    
    round_data = {}  # round_num -> list of matches
    
    # 德甲18支球队，每轮9场比赛
    # 按比赛日分配轮次
    match_day = 0
    current_round_matches = []
    
    for date in sorted_dates:
        day_matches = date_matches[date]
        current_round_matches.extend(day_matches)
        
        # 如果当前轮次已有9场比赛，完成这一轮
        # 或者如果这是最后一天，直接完成
        if len(current_round_matches) >= 9 or date == sorted_dates[-1]:
            if current_round_matches:
                match_day += 1
                round_data[match_day] = current_round_matches
                current_round_matches = []
    
    print('分配了 {} 轮'.format(match_day))
    
    # 插入数据
    processed = 0
    for round_num, round_matches in round_data.items():
        for match in round_matches:
            match_id, match_date, season, home_team, away_team, score_home, score_away, ht_result, \
            ah_handicap, ah_home_odds, ah_away_odds, odd_home, odd_draw, odd_away = match
            
            new_match_id = '{}_{}'.format(LEAGUE_CODE, match_id)
            
            # 构造赔率数据
            odds_data = None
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
                    'initial': {'home': odd_home, 'draw': odd_draw, 'away': odd_away}
                }
            if odds_obj:
                odds_data = json.dumps(odds_obj)
            
            status = 'finished' if score_home is not None else 'scheduled'
            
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
    
    # 查看球队数
    verify_c.execute('''
        SELECT COUNT(DISTINCT home_team) + COUNT(DISTINCT away_team)
        FROM league_match WHERE league_code=? AND home_team IS NOT NULL
    ''', (LEAGUE_CODE,))
    teams = verify_c.fetchone()[0]
    print('参赛球队: {} 支'.format(teams))
    
    # 查看已完赛
    verify_c.execute('SELECT COUNT(*) FROM league_match WHERE league_code=? AND status=?', (LEAGUE_CODE, 'finished'))
    finished = verify_c.fetchone()[0]
    print('已完赛: {} 场'.format(finished))
    
    verify_conn.close()

if __name__ == '__main__':
    import_bundesliga_fixed()
