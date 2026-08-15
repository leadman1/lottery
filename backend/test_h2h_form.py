# -*- coding: utf-8 -*-
import requests
import json

# 获取一场比赛的详情
r = requests.get('http://localhost:8000/api/fetch/league-match/K1_29823')
data = r.json()

print("=== 比赛信息 ===")
match = data.get('match', {})
print(f"{match.get('home_team')} vs {match.get('away_team')} ({match.get('season')}赛季)")

print("\n=== 历史交锋 ===")
h2h = data.get('head_to_head', [])
print(f"共 {len(h2h)} 场")
for h in h2h[:3]:
    print(f"  {h.get('match_date')[:10]} {h.get('home_team')} {h.get('full_score')} {h.get('away_team')} [{h.get('result')}]")

print("\n=== 主队近况 ===")
home_form = data.get('recent_form', {}).get('home', [])
for f in home_form[:5]:
    print(f"  {f.get('match_date')[:10]} {f.get('home_team')} vs {f.get('away_team')} {f.get('full_score')} [{f.get('result')}]")

print("\n=== 客队近况 ===")
away_form = data.get('recent_form', {}).get('away', [])
for f in away_form[:5]:
    print(f"  {f.get('match_date')[:10]} {f.get('home_team')} vs {f.get('away_team')} {f.get('full_score')} [{f.get('result')}]")
