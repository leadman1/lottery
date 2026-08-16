# -*- coding: utf-8 -*-
"""导入德甲2024-2025赛季数据到联赛数据中心"""
import sqlite3
import sys
import os

sys.stdout.reconfigure(encoding='utf-8')

# 路径配置
SOURCE_DB = r"E:\AI编程\彩票系统V1.0（qoder）\database\德甲\history.db"
TARGET_DB = r"E:\AI编程\彩票系统V1.0（qoder）\backend\football_prediction_v2.db"

LEAGUE_CODE = "BUNDESLIGA"
LEAGUE_NAME = "德甲"
SEASON = "2024-2025"

def import_bundesliga_data():
    """导入德甲数据"""
    source_conn = sqlite3.connect(SOURCE_DB)
    target_conn = sqlite3.connect(TARGET_DB)
    
    source_c = source_conn.cursor()
    target_c = target_conn.cursor()
    
    # 查询2024年8月到2025年5月的数据（2024-2025赛季）
    source_c.execute("""
        SELECT match_date, season, home_team, away_team, 
               score_home, score_away, ht_result,
               odd_home, odd_draw, odd_away,
               ah_handicap, ah_home_odds, ah_away_odds
        FROM matches 
        WHERE match_date >= '2024-08-01' AND match_date <= '2025-05-31'
        ORDER BY match_date
    """)
    
    rows = source_c.fetchall()
    print(f"找到 {len(rows)} 场比赛")
    
    imported = 0
    skipped = 0
    teams = set()
    errors = []
    
    for row in rows:
        match_date, season, home_team, away_team, score_home, score_away, ht_result, \
            odd_home, odd_draw, odd_away, ah_handicap, ah_home_odds, ah_away_odds = row
        
        # 判断胜平负结果
        if score_home > score_away:
            result = "H"  # 主胜
        elif score_home < score_away:
            result = "A"  # 客胜
        else:
            result = "D"  # 平局
        
        try:
            target_c.execute("""
                INSERT OR IGNORE INTO history_kleague (
                    league_code, season, match_date,
                    home_team, away_team, home_score, away_score, result,
                    euro_initial_home, euro_initial_draw, euro_initial_away,
                    ah_initial_handicap, ah_initial_home_odds, ah_initial_away_odds
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                LEAGUE_CODE, SEASON, match_date,
                home_team, away_team, score_home, score_away, result,
                odd_home, odd_draw, odd_away,
                ah_handicap, ah_home_odds, ah_away_odds
            ))
            
            if target_c.rowcount > 0:
                imported += 1
            else:
                skipped += 1
                
            teams.add(home_team)
            teams.add(away_team)
            
        except Exception as e:
            if len(errors) < 5:
                errors.append(f"导入失败: {home_team} vs {away_team}: {e}")
            skipped += 1
    
    # 保存球队映射
    for team in teams:
        try:
            target_c.execute("""
                INSERT OR IGNORE INTO teams_mapping (league_code, local_name)
                VALUES (?, ?)
            """, (LEAGUE_CODE, team))
        except:
            pass
    
    target_conn.commit()
    source_conn.close()
    target_conn.close()
    
    print(f"导入完成: 成功 {imported} 条, 跳过 {skipped} 条, 共 {len(teams)} 支球队")
    
    if errors:
        print("\n前几个错误:")
        for e in errors:
            print(f"  {e}")
    
    return imported, skipped, teams

def verify_import():
    """验证导入结果"""
    conn = sqlite3.connect(TARGET_DB)
    c = conn.cursor()
    
    # 验证数据
    c.execute("SELECT COUNT(*) FROM history_kleague WHERE league_code=? AND season=?", (LEAGUE_CODE, SEASON))
    count = c.fetchone()[0]
    print(f"\n验证: 德甲{SEASON}赛季共 {count} 场比赛")
    
    # 球队列表
    c.execute("""
        SELECT DISTINCT home_team FROM history_kleague WHERE league_code=? AND season=?
        UNION
        SELECT DISTINCT away_team FROM history_kleague WHERE league_code=? AND season=?
    """, (LEAGUE_CODE, SEASON, LEAGUE_CODE, SEASON))
    teams = [r[0] for r in c.fetchall()]
    print(f"球队数: {len(teams)}")
    print("球队列表:", teams[:5], "..." if len(teams) > 5 else "")
    
    # 查看所有赛季
    c.execute("SELECT DISTINCT season FROM history_kleague WHERE league_code=? ORDER BY season", (LEAGUE_CODE,))
    seasons = [r[0] for r in c.fetchall()]
    print(f"\n德甲已导入赛季: {seasons}")
    
    conn.close()

if __name__ == "__main__":
    print("=" * 50)
    print("导入德甲2024-2025赛季数据到联赛数据中心")
    print("=" * 50)
    
    # 导入数据
    imported, skipped, teams = import_bundesliga_data()
    
    # 验证
    verify_import()
    
    print("\n导入完成！")
    print(f"- 联赛: {LEAGUE_NAME}")
    print(f"- 赛季: {SEASON}")
    print(f"- 导入: {imported} 场")
