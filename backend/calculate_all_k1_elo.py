# -*- coding: utf-8 -*-
"""
计算K1联赛所有赛季的Elo数据（每轮独立存储）
"""
import sqlite3
import os
import sys
import re
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

def extract_round_number(round_str):
    """从 '第1轮' 提取数字 1"""
    if not round_str:
        return None
    match = re.search(r'\d+', str(round_str))
    return int(match.group()) if match else None

def calculate_all_elo():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    print("=" * 70)
    print("计算K1联赛所有赛季Elo数据")
    print("=" * 70)
    
    # Elo配置
    INITIAL_ELO = 1500.0
    K_FACTOR = 32.0
    HOME_ADVANTAGE = 50.0
    REGRESSION_ANCHOR = 1500.0
    REGRESSION_FACTOR = 0.90
    
    # 先清空K1联赛的旧Elo数据
    print("\n【0. 清空K1联赛旧Elo数据】")
    c.execute("DELETE FROM team_elo_round WHERE league_code='K1'")
    print(f"   删除 {c.rowcount} 条旧记录")
    conn.commit()
    print("\n【1. 获取比赛数据】")
    c.execute('''
        SELECT id, season, match_date, round_number, home_team, away_team, home_score, away_score
        FROM history_kleague
        WHERE home_score IS NOT NULL AND away_score IS NOT NULL
        ORDER BY season, match_date
    ''')
    all_matches = c.fetchall()
    print(f"   总比赛数: {len(all_matches)}")
    
    # 按赛季分组
    from collections import defaultdict
    seasons_data = defaultdict(list)
    for m in all_matches:
        seasons_data[m[1]].append(m)
    
    # 获取已有Elo数据的赛季
    c.execute("SELECT DISTINCT season FROM team_elo_round WHERE league_code='K1'")
    existing_seasons = {r[0] for r in c.fetchall()}
    print(f"   已有Elo的赛季: {sorted(existing_seasons)}")
    
    total_inserted = 0
    
    # 处理每个赛季
    for season in sorted(seasons_data.keys()):
        matches = seasons_data[season]
        print(f"\n【处理 {season} 赛季】")
        
        # 赛季开始前，初始化Elo
        # 如果不是第一个赛季，从上赛季继承并回归
        if season != '2020':
            prev_season = str(int(season) - 1)
            # 获取上赛季最后轮的Elo
            c.execute('''
                SELECT team_name, elo FROM team_elo_round 
                WHERE league_code='K1' AND season=? 
                AND round_number = (SELECT MAX(round_number) FROM team_elo_round WHERE season=?)
            ''', (prev_season, prev_season))
            prev_elo = {r[0]: r[1] for r in c.fetchall()}
            print(f"   从 {prev_season} 赛季继承 {len(prev_elo)} 支球队")
        else:
            prev_elo = {}
        
        # 初始化球队Elo
        team_elo = {}
        for team_name, elo in prev_elo.items():
            # 应用赛季回归
            team_elo[team_name] = REGRESSION_ANCHOR * (1 - REGRESSION_FACTOR) + elo * REGRESSION_FACTOR
        
        # 按轮次组织比赛
        round_matches = defaultdict(list)
        for m in matches:
            round_num = extract_round_number(m[3])
            if round_num:
                round_matches[round_num].append(m)
        
        season_inserted = 0
        for round_num in sorted(round_matches.keys()):
            round_m = round_matches[round_num]
            
            # 保存轮次开始前的Elo
            for match in round_m:
                home_team = match[4]
                away_team = match[5]
                
                for team in [home_team, away_team]:
                    if team not in team_elo:
                        team_elo[team] = INITIAL_ELO
            
            # 计算期望得分
            elo_changes = {}
            for match in round_m:
                home_team = match[4]
                away_team = match[5]
                home_score = match[6]
                away_score = match[7]
                match_date = match[2]
                
                # 获取Elo（赛前）
                home_elo = team_elo.get(home_team, INITIAL_ELO)
                away_elo = team_elo.get(away_team, INITIAL_ELO)
                
                # 计算期望得分
                expected_home = 1 / (1 + 10 ** ((away_elo - home_elo - HOME_ADVANTAGE) / 400))
                expected_away = 1 - expected_home
                
                # 实际得分
                if home_score > away_score:
                    actual_home, actual_away = 1.0, 0.0
                elif home_score < away_score:
                    actual_home, actual_away = 0.0, 1.0
                else:
                    actual_home, actual_away = 0.5, 0.5
                
                # 计算Elo变化
                change_home = K_FACTOR * (actual_home - expected_home)
                change_away = K_FACTOR * (actual_away - expected_away)
                
                elo_changes[home_team] = change_home
                elo_changes[away_team] = change_away
                
                # 更新Elo
                team_elo[home_team] = home_elo + change_home
                team_elo[away_team] = away_elo + change_away
            
            # 保存轮次结束后的Elo到数据库
            for team_name, elo_after in team_elo.items():
                c.execute('''
                    INSERT OR REPLACE INTO team_elo_round (
                        league_code, season, round_number, team_name, 
                        elo, match_date, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    'K1', season, round_num, team_name,
                    round(elo_after, 1),
                    match_date, datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                ))
                season_inserted += 1
        
        conn.commit()
        total_inserted += season_inserted
        print(f"   插入 {season_inserted} 条Elo记录")
    
    print(f"\n【2. 总计插入 {total_inserted} 条记录】")
    
    # 验证结果
    print("\n【3. 验证结果】")
    c.execute('''
        SELECT season, COUNT(DISTINCT round_number) as rounds, COUNT(*) as records
        FROM team_elo_round WHERE league_code='K1'
        GROUP BY season ORDER BY season
    ''')
    for r in c.fetchall():
        print(f"   {r[0]}赛季: {r[1]}轮, {r[2]}条")
    
    print("\n2020赛季第1轮Elo排名:")
    c.execute('''
        SELECT team_name, elo FROM team_elo_round
        WHERE league_code='K1' AND season='2020' AND round_number=1
        ORDER BY elo DESC LIMIT 5
    ''')
    for r in c.fetchall():
        print(f"   {r[0]}: {r[1]:.0f}")
    
    conn.close()
    print("\n" + "=" * 70)
    print("Elo计算完成！")
    print("=" * 70)

if __name__ == '__main__':
    calculate_all_elo()
