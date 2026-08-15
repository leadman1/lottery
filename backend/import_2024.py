# -*- coding: utf-8 -*-
"""导入2024赛季K联赛数据"""
import sqlite3
import openpyxl
import re
import sys
sys.stdout.reconfigure(encoding='utf-8')

EXCEL_PATH = r'c:\Users\Administrator\WorkBuddy\20260524112247\韩K联_数据总表_2020-2026.xlsx'
DB_PATH = 'football_prediction_v2.db'

print('=== 导入2024赛季K联赛数据 ===')

wb = openpyxl.load_workbook(EXCEL_PATH)
ws = wb.active

headers = [ws.cell(1, col).value for col in range(1, ws.max_column + 1)]
season_idx = headers.index('赛季')
round_idx = headers.index('轮次')
date_idx = headers.index('比赛日期')
home_idx = headers.index('主队')
away_idx = headers.index('客队')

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
    else:
        return num

imported = 0
for row_num in range(2, ws.max_row + 1):
    season = ws.cell(row_num, season_idx + 1).value
    if season != 2024:
        continue
    
    round_val = ws.cell(row_num, round_idx + 1).value
    match_date = ws.cell(row_num, date_idx + 1).value
    home_team = ws.cell(row_num, home_idx + 1).value
    away_team = ws.cell(row_num, away_idx + 1).value
    
    if not home_team:
        continue
    
    c.execute("""
        INSERT INTO history_kleague (league_code, season, round_name, match_date, home_team, away_team)
        VALUES (?, ?, ?, ?, ?, ?)
    """, ('K1', str(season), str(round_val) if round_val else None,
          str(match_date) if match_date else None, home_team, away_team))
    imported += 1

conn.commit()

# 同步到league_match
c.execute('SELECT id, round_name FROM history_kleague WHERE league_code=? AND season=?', ('K1', '2024'))
records = c.fetchall()

for record_id, round_name in records:
    round_num = extract_round_num(round_name)
    c.execute("""
        INSERT INTO league_match (match_id, league_code, season, round_number, round_name,
            home_team, away_team, match_date, status, created_at)
        SELECT ?, league_code, season, ?, round_name, home_team, away_team, match_date, 'FINISHED', datetime('now')
        FROM history_kleague WHERE id=?
    """, (f'K1_{record_id}', round_num, record_id))

# 创建赛季记录
c.execute('INSERT OR IGNORE INTO league_season (league_code, season, is_current) VALUES (?, ?, 0)', ('K1', '2024'))

conn.commit()
conn.close()
wb.close()

print(f'导入完成: {imported} 条')
