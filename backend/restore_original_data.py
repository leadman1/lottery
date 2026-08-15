# -*- coding: utf-8 -*-
"""
恢复原始数据
只保留 team_elo_round 表中的计算结果
不修改 history_kleague 表中的原始数据
"""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

def restore_original_data():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    print("=" * 60)
    print("恢复原始数据")
    print("=" * 60)
    
    # 恢复 history_kleague 表的 Elo 字段为 NULL
    print("\n1. 将 history_kleague 的 Elo 字段恢复为 NULL")
    c.execute("""
        UPDATE history_kleague 
        SET home_elo_before = NULL,
            away_elo_before = NULL,
            home_elo_after = NULL,
            away_elo_after = NULL,
            elo_change_home = NULL,
            elo_change_away = NULL
    """)
    print(f"   已清空 {c.rowcount} 条记录的 Elo 字段")
    
    # 检查 team_elo_round 表中的数据
    print("\n2. team_elo_round 表中的数据")
    c.execute("""
        SELECT league_code, season, COUNT(DISTINCT round_number) as rounds, COUNT(*) as records
        FROM team_elo_round
        GROUP BY league_code, season
        ORDER BY league_code, season
    """)
    for r in c.fetchall():
        print(f"   {r[0]} {r[1]}赛季: {r[2]}轮, {r[3]}条记录")
    
    conn.commit()
    conn.close()
    
    print("\n" + "=" * 60)
    print("原始数据已恢复！")
    print("=" * 60)
    print("\n说明:")
    print("- history_kleague 表中的原始数据已恢复")
    print("- team_elo_round 表中的 Elo 计算结果已保留")
    print("- 如果需要重新计算，请使用 calculate_kleague_elo.py 脚本")

if __name__ == '__main__':
    restore_original_data()
