# -*- coding: utf-8 -*-
"""导入完整K联赛数据（含赔率）"""
import sqlite3
import openpyxl
import re
import json
import sys
sys.stdout.reconfigure(encoding='utf-8')

EXCEL_PATH = r'c:\Users\Administrator\WorkBuddy\20260524112247\韩K联_数据总表_2020-2026.xlsx'
DB_PATH = 'football_prediction_v2.db'

print('=== 导入完整K联赛数据（含赔率）===')

wb = openpyxl.load_workbook(EXCEL_PATH)
ws = wb.active

headers = [ws.cell(1, col).value for col in range(1, ws.max_column + 1)]

def get_col(name):
    try:
        return headers.index(name)
    except:
        return -1

season_idx = get_col('赛季')
round_idx = get_col('轮次')
date_idx = get_col('比赛日期')
home_idx = get_col('主队')
away_idx = get_col('客队')
score_idx = get_col('全场比分')
half_idx = get_col('半场比分')
ah_initial_hc_idx = get_col('澳初_盘口')
ah_initial_home_idx = get_col('澳初_上盘水')
ah_initial_away_idx = get_col('澳初_下盘水')
ah_final_hc_idx = get_col('澳终_盘口')
ah_final_home_idx = get_col('澳终_上盘水')
ah_final_away_idx = get_col('澳终_下盘水')
euro_company_idx = get_col('欧赔_公司')
euro_initial_home_idx = get_col('欧初_胜')
euro_initial_draw_idx = get_col('欧初_平')
euro_initial_away_idx = get_col('欧初_负')
euro_final_home_idx = get_col('欧终_胜')
euro_final_draw_idx = get_col('欧终_平')
euro_final_away_idx = get_col('欧终_负')

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

def extract_round_num(round_name):
    if not round_name:
        return 1
    name = str(round_name)
    match = re.search(r'(\d+)', name)
    if not match:
        return 1
    num = int(match.group(1))
    if '冠军' in name:
        return 100 + num
    elif '保级' in name:
        return 200 + num
    elif '附加赛' in name or '欧协联' in name:
        return 300 + num
    return num

# 清空K1数据
c.execute('DELETE FROM history_kleague WHERE league_code=?', ('K1',))
c.execute('DELETE FROM league_match WHERE league_code=?', ('K1',))
c.execute('DELETE FROM league_season WHERE league_code=?', ('K1',))
conn.commit()
print('已清空K1数据')

imported = 0
for row_num in range(2, ws.max_row + 1):
    season = ws.cell(row_num, season_idx + 1).value
    if not season:
        continue
    
    round_val = ws.cell(row_num, round_idx + 1).value
    match_date = ws.cell(row_num, date_idx + 1).value
    home_team = ws.cell(row_num, home_idx + 1).value
    away_team = ws.cell(row_num, away_idx + 1).value
    full_score = ws.cell(row_num, score_idx + 1).value if score_idx >= 0 else None
    half_score = ws.cell(row_num, half_idx + 1).value if half_idx >= 0 else None
    
    # 赔率数据
    ah_initial_hc = ws.cell(row_num, ah_initial_hc_idx + 1).value if ah_initial_hc_idx >= 0 else None
    ah_initial_home = ws.cell(row_num, ah_initial_home_idx + 1).value if ah_initial_home_idx >= 0 else None
    ah_initial_away = ws.cell(row_num, ah_initial_away_idx + 1).value if ah_initial_away_idx >= 0 else None
    ah_final_hc = ws.cell(row_num, ah_final_hc_idx + 1).value if ah_final_hc_idx >= 0 else None
    ah_final_home = ws.cell(row_num, ah_final_home_idx + 1).value if ah_final_home_idx >= 0 else None
    ah_final_away = ws.cell(row_num, ah_final_away_idx + 1).value if ah_final_away_idx >= 0 else None
    
    euro_company = ws.cell(row_num, euro_company_idx + 1).value if euro_company_idx >= 0 else None
    euro_initial_home = ws.cell(row_num, euro_initial_home_idx + 1).value if euro_initial_home_idx >= 0 else None
    euro_initial_draw = ws.cell(row_num, euro_initial_draw_idx + 1).value if euro_initial_draw_idx >= 0 else None
    euro_initial_away = ws.cell(row_num, euro_initial_away_idx + 1).value if euro_initial_away_idx >= 0 else None
    euro_final_home = ws.cell(row_num, euro_final_home_idx + 1).value if euro_final_home_idx >= 0 else None
    euro_final_draw = ws.cell(row_num, euro_final_draw_idx + 1).value if euro_final_draw_idx >= 0 else None
    euro_final_away = ws.cell(row_num, euro_final_away_idx + 1).value if euro_final_away_idx >= 0 else None
    
    if not home_team:
        continue
    
    # 解析比分
    home_score, away_score = None, None
    if full_score:
        try:
            parts = str(full_score).split('-')
            home_score = int(parts[0])
            away_score = int(parts[1])
        except:
            pass
    
    # 插入history_kleague
    c.execute("""
        INSERT INTO history_kleague (
            league_code, season, round_name, match_date, home_team, away_team,
            home_score, away_score, half_score,
            ah_initial_handicap, ah_initial_home_odds, ah_initial_away_odds,
            ah_final_handicap, ah_final_home_odds, ah_final_away_odds,
            euro_company, euro_initial_home, euro_initial_draw, euro_initial_away,
            euro_final_home, euro_final_draw, euro_final_away
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        'K1', str(season), str(round_val) if round_val else None,
        str(match_date) if match_date else None, home_team, away_team,
        home_score, away_score, str(half_score) if half_score else None,
        ah_initial_hc, ah_initial_home, ah_initial_away,
        ah_final_hc, ah_final_home, ah_final_away,
        euro_company, euro_initial_home, euro_initial_draw, euro_initial_away,
        euro_final_home, euro_final_draw, euro_final_away
    ))
    imported += 1

conn.commit()

# 同步到league_match
c.execute('SELECT id, round_name FROM history_kleague WHERE league_code=?', ('K1',))
records = c.fetchall()

for record_id, round_name in records:
    round_num = extract_round_num(round_name)
    # 构建赔率JSON
    odds_data = {}
    c.execute('SELECT ah_initial_handicap, ah_initial_home_odds, ah_initial_away_odds, ah_final_handicap, ah_final_home_odds, ah_final_away_odds, euro_company, euro_initial_home, euro_initial_draw, euro_initial_away, euro_final_home, euro_final_draw, euro_final_away FROM history_kleague WHERE id=?', (record_id,))
    odds = c.fetchone()
    if odds:
        odds_data = {
            'ah_initial': {'handicap': odds[0], 'home_odds': odds[1], 'away_odds': odds[2]},
            'ah_final': {'handicap': odds[3], 'home_odds': odds[4], 'away_odds': odds[5]},
            'euro': {
                'company': odds[6],
                'initial': {'home': odds[7], 'draw': odds[8], 'away': odds[9]},
                'final': {'home': odds[10], 'draw': odds[11], 'away': odds[12]}
            }
        }
    
    c.execute("""
        INSERT INTO league_match (match_id, league_code, season, round_number, round_name,
            home_team, away_team, home_score, away_score, match_date, status, odds_data, created_at)
        SELECT ?, league_code, season, ?, round_name, home_team, away_team, home_score, away_score, 
               match_date, 'FINISHED', ?, datetime('now')
        FROM history_kleague WHERE id=?
    """, (f'K1_{record_id}', round_num, json.dumps(odds_data, ensure_ascii=False), record_id))

# 创建赛季记录
c.execute('INSERT OR IGNORE INTO league_season (league_code, season, is_current) SELECT DISTINCT league_code, season, 0 FROM history_kleague WHERE league_code=?', ('K1',))

conn.commit()
conn.close()
wb.close()

print(f'导入完成: {imported} 条')
