# -*- coding: utf-8 -*-
"""
检查神户胜利船 vs 鹿岛鹿角的比赛分布
"""
import pandas as pd
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

EXCEL_PATH = r"C:\Users\Administrator\WorkBuddy\20260524112247\日职_数据总表_2020-2027.xlsx"

# 读取Excel
df = pd.read_excel(EXCEL_PATH, sheet_name='数据')

print('查找 神户胜利船 vs 鹿岛鹿角 的所有比赛:')
print('=' * 80)

for idx, row in df.iterrows():
    home = str(row.get('主队', ''))
    away = str(row.get('客队', ''))
    
    if ('神户' in home and '鹿岛' in away) or ('神户' in away and '鹿岛' in home):
        season = row.get('赛季')
        round_num = row.get('轮次')
        match_date = row.get('比赛日期')
        score = row.get('全场比分')
        print(f"赛季:{season}, 轮次:{round_num}, 日期:{match_date}, {home} vs {away}, 比分:{score}")

print()
print('2026和2026-2027赛季的轮次分布:')
print('=' * 80)

for season_name in ['2026', '2026-2027']:
    df_season = df[df['赛季'] == season_name]
    if len(df_season) > 0:
        print(f"\n【{season_name}赛季】共{len(df_season)}场")
        print("轮次分布:")
        print(df_season['轮次'].value_counts().sort_index())
        
        # 显示前3场和后3场
        print("前3场:")
        for idx, row in df_season.head(3).iterrows():
            print(f"  {row.get('比赛日期')} {row.get('轮次')} {row.get('主队')} vs {row.get('客队')}")
        
        print("后3场:")
        for idx, row in df_season.tail(3).iterrows():
            print(f"  {row.get('比赛日期')} {row.get('轮次')} {row.get('主队')} vs {row.get('客队')}")
