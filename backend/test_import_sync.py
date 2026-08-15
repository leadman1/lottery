# -*- coding: utf-8 -*-
"""快速测试导入API"""
import requests
import sys
import os
sys.stdout.reconfigure(encoding='utf-8')

BASE_URL = 'http://localhost:8000'
EXCEL_PATH = r'c:\Users\Administrator\WorkBuddy\20260524112247\韩K联_数据总表_2020-2026.xlsx'

print('=== 测试导入API ===')

if not os.path.exists(EXCEL_PATH):
    print(f'Excel文件不存在: {EXCEL_PATH}')
    exit(1)

# 上传并执行导入
print('\n上传Excel文件...')
files = {'file': open(EXCEL_PATH, 'rb')}
data = {
    'league_code': 'K1',
    'league_name': '韩K联',
    'season_field': '赛季',
    'round_field': '轮次',
    'date_field': '比赛日期',
    'home_field': '主队',
    'away_field': '客队',
    'score_field': '全场比分',
    'half_score_field': '半场比分',
    'ah_initial_hc': '澳初_盘口',
    'ah_initial_home': '澳初_上盘水',
    'ah_initial_away': '澳初_下盘水',
    'ah_final_hc': '澳终_盘口',
    'ah_final_home': '澳终_上盘水',
    'ah_final_away': '澳终_下盘水',
    'euro_company': '欧赔_公司',
    'euro_initial_home': '欧初_胜',
    'euro_initial_draw': '欧初_平',
    'euro_initial_away': '欧初_负',
    'euro_final_home': '欧终_胜',
    'euro_final_draw': '欧终_平',
    'euro_final_away': '欧终_负',
}

try:
    r = requests.post(f'{BASE_URL}/api/import/execute', data=data, files=files)
    print(f'Status: {r.status_code}')
    result = r.json()
    print(f'Result: {result}')
    
    if result.get('code') == 0:
        print(f'\n成功导入: {result["data"]["imported"]} 条')
        
        # 验证数据同步
        import sqlite3
        conn = sqlite3.connect('football_prediction_v2.db')
        c = conn.cursor()
        
        print('\n=== 验证数据同步 ===')
        
        c.execute('SELECT COUNT(*) FROM history_kleague WHERE league_code="K1"')
        print(f'history_kleague: {c.fetchone()[0]} 条')
        
        c.execute('SELECT COUNT(*) FROM league_match WHERE league_code="K1"')
        print(f'league_match: {c.fetchone()[0]} 条')
        
        c.execute('SELECT COUNT(*) FROM league_season WHERE league_code="K1"')
        print(f'league_season: {c.fetchone()[0]} 条')
        
        conn.close()
        
except Exception as e:
    print(f'Error: {e}')
finally:
    files['file'].close()
