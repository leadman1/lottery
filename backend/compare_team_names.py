# -*- coding: utf-8 -*-
import csv
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

# 读取CSV中的所有球队
csv_path = r'C:\Users\Administrator\WorkBuddy\20260524112247\韩K联_数据总表_2020-2026.csv'

csv_teams = {}
with open(csv_path, 'r', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    for row in reader:
        home_en = row.get('主队(英)', '').strip()
        home_cn = row.get('主队', '').strip()
        away_en = row.get('客队(英)', '').strip()
        away_cn = row.get('客队', '').strip()
        
        if home_en and home_cn:
            csv_teams[home_en] = home_cn
        if away_en and away_cn:
            csv_teams[away_en] = away_cn

# 读取数据库中的球队
conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()
cursor.execute('SELECT DISTINCT home_team FROM league_match WHERE league_code="K1" ORDER BY home_team')
db_teams = [row[0] for row in cursor.fetchall()]

print('=== CSV球队名称 vs 数据库球队名称对比 ===\n')
print('CSV英文名                    -> CSV中文名              | 数据库中文名')
print('-' * 80)

for en, csv_cn in sorted(csv_teams.items()):
    db_cn = 'N/A'
    for db_t in db_teams:
        # 检查是否有关联
        if en.lower() in db_t.lower() or db_t.lower() in en.lower():
            db_cn = db_t
            break
        if csv_cn.replace('队', '').replace('联', '') in db_t:
            db_cn = db_t
            break
    
    match = '✓' if csv_cn == db_cn else '✗'
    print(f'{en:<30} -> {csv_cn:<20} | {db_cn} {match}')

conn.close()
