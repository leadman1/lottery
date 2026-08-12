# -*- coding: utf-8 -*-
import csv
import sys
import os

# 设置输出编码
sys.stdout.reconfigure(encoding='utf-8')

# 尝试找到韩K联CSV文件
csv_path = r'C:\Users\Administrator\WorkBuddy\20260524112247\韩K联_数据总表_2020-2026.csv'

# 如果找不到，用glob搜索
if not os.path.exists(csv_path):
    import glob
    files = glob.glob(r'C:\Users\Administrator\WorkBuddy\20260524112247\*韩K联*.csv')
    if files:
        csv_path = files[0]

print(f'文件路径: {csv_path}')
print(f'文件存在: {os.path.exists(csv_path)}')

if os.path.exists(csv_path):
    # 读取CSV文件（跳过BOM）
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        
        # 读取表头
        headers = next(reader)
        print(f'\n=== CSV表头 ({len(headers)}列) ===')
        for i, h in enumerate(headers):
            print(f'  {i}: {h}')
        
        # 读取前3行数据
        print('\n=== 前3行数据 ===')
        for i, row in enumerate(reader):
            if i >= 3:
                break
            print(f'\n第{i+1}行:')
            for j, (h, v) in enumerate(zip(headers, row)):
                if v:
                    print(f'  {h}: {v}')
    
    # 统计各赛季数据
    print('\n=== 各赛季数据统计 ===')
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        seasons = {}
        rounds = {}
        for row in reader:
            season = row.get('赛季', '')
            round_num = row.get('轮次', row.get('round', ''))
            if season:
                seasons[season] = seasons.get(season, 0) + 1
                if round_num:
                    key = f'{season}-{round_num}'
                    rounds[key] = rounds.get(key, 0) + 1
        
        for season, cnt in sorted(seasons.items()):
            print(f'  {season}: {cnt}场')
        
        print(f'\n总计: {sum(seasons.values())}场')
        
        # 显示轮次信息
        print('\n=== 轮次分布 ===')
        for key in sorted(rounds.keys())[:20]:
            print(f'  {key}: {rounds[key]}场')
