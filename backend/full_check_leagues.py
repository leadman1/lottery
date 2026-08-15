# -*- coding: utf-8 -*-
"""
全面检查各联赛数据导入和显示问题
"""
import sqlite3
import requests
import json

conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

print('=' * 60)
print('联赛数据全面检查报告')
print('=' * 60)

# 1. 检查各联赛比赛数据
print('\n【1. 比赛数据检查】')
c.execute('''
    SELECT league_code, 
           COUNT(*) as matches,
           COUNT(DISTINCT season) as seasons,
           COUNT(DISTINCT home_team) + COUNT(DISTINCT away_team) as total_teams,
           COUNT(CASE WHEN home_score IS NOT NULL THEN 1 END) as finished
    FROM league_match 
    GROUP BY league_code 
    ORDER BY matches DESC
''')
print('联赛          比赛数  赛季  球队   已完赛')
print('-' * 50)
for r in c.fetchall():
    league, matches, seasons, teams, finished = r
    print('{:12} {:6}  {:3}   {:4}   {:5}'.format(league, matches, seasons, teams, finished))

# 2. 检查各联赛积分榜数据
print('\n【2. 积分榜数据检查】')
c.execute('''
    SELECT league_code, season, 
           COUNT(DISTINCT team_name) as teams,
           MAX(round_number) as max_round
    FROM team_season_stats 
    GROUP BY league_code, season
    ORDER BY league_code, season
''')
print('联赛          赛季        球队  最大轮次')
print('-' * 50)
prev_league = ''
for r in c.fetchall():
    league, season, teams, max_round = r
    if league != prev_league:
        print()
        prev_league = league
    print('{:12} {:12} {:4}   {:4}'.format(league, season, teams, max_round))

# 3. 检查各联赛Elo数据
print('\n【3. Elo数据检查】')
c.execute('''
    SELECT league_code, season,
           COUNT(DISTINCT team_name) as teams,
           COUNT(*) as records,
           MIN(round_number) as min_round,
           MAX(round_number) as max_round
    FROM team_elo_round 
    GROUP BY league_code, season
    ORDER BY league_code, season
''')
print('联赛          赛季        球队  记录  最小轮  最大轮')
print('-' * 60)
prev_league = ''
for r in c.fetchall():
    league, season, teams, records, min_r, max_r = r
    if league != prev_league:
        print()
        prev_league = league
    print('{:12} {:12} {:4}  {:5}   {:4}    {:4}'.format(league, season, teams, records, min_r, max_r))

# 4. 检查round_name格式
print('\n【4. 轮次名称格式检查】')
c.execute('''
    SELECT league_code, round_name, COUNT(*) as cnt
    FROM league_match
    WHERE round_name IS NOT NULL
    GROUP BY league_code, round_name
    HAVING cnt NOT BETWEEN 8 AND 24
    ORDER BY league_code
''')
issues = c.fetchall()
if issues:
    print('发现异常轮次（场次不在8-24范围）:')
    for r in issues[:20]:
        print('  {}: {} ({}场)'.format(r[0], r[1], r[2]))
else:
    print('所有轮次场次正常')

# 5. 检查积分榜球队数量是否合理
print('\n【5. 积分榜球队数量合理性检查】')
c.execute('''
    SELECT league_code, season, COUNT(DISTINCT team_name) as teams
    FROM team_season_stats 
    WHERE round_number = 1
    GROUP BY league_code, season
    ORDER BY teams DESC
''')
print('联赛          赛季        第1轮球队数')
print('-' * 40)
for r in c.fetchall():
    league, season, teams = r
    status = '✓' if 10 <= teams <= 24 else '⚠'
    print('{} {:12} {:12} {:4} {}'.format(status, league, season, teams, '(正常)' if 10 <= teams <= 24 else '(异常)'))

# 6. 测试API
print('\n【6. API测试】')
test_leagues = ['EPL', 'BUNDESLIGA', 'SERIEA', 'LALIGA', 'LIGUE1', 'K1', 'NOR', 'SCO']
for league in test_leagues:
    try:
        # 测试积分榜API
        r1 = requests.get('http://localhost:8000/api/league/{}/standings'.format(league), timeout=5)
        data1 = r1.json()
        standings_ok = data1.get('code') == 0 and len(data1.get('data', {}).get('standings', [])) > 0
        
        # 测试Elo排行API
        r2 = requests.get('http://localhost:8000/api/league/{}/elo/ranking?limit=3'.format(league), timeout=5)
        data2 = r2.json()
        elo_ok = data2.get('code') == 0 and len(data2.get('data', {}).get('rankings', [])) > 0
        
        status = '✓' if (standings_ok and elo_ok) else '⚠'
        print('{} {} 积分榜:{} Elo:{}'.format(
            status, league,
            '✓' if standings_ok else '✗',
            '✓' if elo_ok else '✗'
        ))
    except Exception as e:
        print('✗ {} API错误: {}'.format(league, str(e)[:50]))

conn.close()
print('\n' + '=' * 60)
print('检查完成')
print('=' * 60)
