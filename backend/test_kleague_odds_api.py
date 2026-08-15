# -*- coding: utf-8 -*-
import requests
import sys
sys.stdout.reconfigure(encoding='utf-8')

print('=' * 60)
print('测试K联赛历史规律API（含赔率数据）')
print('=' * 60)

# 测试1：历史规律统计
print('\n【1. 历史规律统计】')
r = requests.get('http://localhost:8000/api/history/stats?league=K1', timeout=5)
data = r.json()
if data.get('code') == 0:
    stats = data.get('data', {})
    print(f'  总场次: {stats.get("total_matches")}')
    print(f'  主队胜率: {stats.get("home_win_rate")}%')
    print(f'  平局率: {stats.get("draw_rate")}%')
    print(f'  客队胜率: {stats.get("away_win_rate")}%')
else:
    print(f'  错误: {data}')

# 测试2：历史比赛列表（检查赔率字段）
print('\n【2. 历史比赛列表（含赔率）】')
r = requests.get('http://localhost:8000/api/history/matches?league=K1&page=1&page_size=3', timeout=5)
data = r.json()
if data.get('code') == 0:
    matches = data.get('data', {}).get('matches', [])
    print(f'  返回 {len(matches)} 场比赛')
    for m in matches[:3]:
        print(f'\n  {m.get("match_date")} {m.get("home_team")} vs {m.get("away_team")} ({m.get("home_score")}-{m.get("away_score")})')
        print(f'    亚盘初盘: {m.get("ah_initial_handicap")}, 水位: {m.get("ah_initial_home_odds")}/{m.get("ah_initial_away_odds")}')
        print(f'    亚盘终盘: {m.get("ah_final_handicap")}, 水位: {m.get("ah_final_home_odds")}/{m.get("ah_final_away_odds")}')
        print(f'    欧赔初赔: 胜{m.get("euro_initial_home")} 平{m.get("euro_initial_draw")} 负{m.get("euro_initial_away")}')
        print(f'    欧赔终赔: 胜{m.get("euro_final_home")} 平{m.get("euro_final_draw")} 负{m.get("euro_final_away")}')
        print(f'    半场比分: {m.get("half_score")}')

print('\n测试完成！')
