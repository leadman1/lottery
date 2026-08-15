# -*- coding: utf-8 -*-
"""
迁移K联赛赔率数据到主数据库
从 history.db 的 matches 表提取亚盘和欧赔数据
"""
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

print('=' * 60)
print('迁移K联赛赔率数据')
print('=' * 60)

# 连接数据库
history_db = sqlite3.connect('database/K联赛/history.db')
main_db = sqlite3.connect('backend/football_prediction_v2.db')

history_c = history_db.cursor()
main_c = main_db.cursor()

# 1. 先检查history_kleague表结构
print('\n【1. 检查主数据库表结构】')
main_c.execute("PRAGMA table_info(history_kleague)")
cols = [col[1] for col in main_c.fetchall()]
print(f'当前字段: {cols}')

# 2. 检查是否需要添加赔率字段
needed_fields = ['ah_handicap', 'ah_home_odds', 'ah_away_odds', 'odd_home', 'odd_draw', 'odd_away', 'p_over_25', 'p_under_25']
missing_fields = [f for f in needed_fields if f not in cols]
print(f'\n缺失字段: {missing_fields}')

# 3. 添加缺失字段
if missing_fields:
    print('\n【2. 添加赔率字段】')
    for field in missing_fields:
        try:
            main_c.execute(f"ALTER TABLE history_kleague ADD COLUMN {field} REAL")
            print(f'  ✓ 添加字段: {field}')
        except Exception as e:
            print(f'  ✗ 添加失败 {field}: {e}')
    main_db.commit()

# 4. 检查history.db中的数据
print('\n【3. 检查历史数据库中的赔率数据】')
history_c.execute("SELECT COUNT(*) FROM matches WHERE ah_handicap IS NOT NULL")
print(f'有亚盘数据的比赛: {history_c.fetchone()[0]}')

# 5. 关联迁移数据
print('\n【4. 开始迁移赔率数据】')
# 通过球队名称和日期关联
main_c.execute("""
    SELECT m.id, m.season, m.match_date, m.home_team, m.away_team
    FROM history_kleague m
    WHERE m.ah_handicap IS NULL
    LIMIT 5
""")
samples = main_c.fetchall()
print(f'需要更新的比赛（无赔率数据）: {main_c.execute(\"SELECT COUNT(*) FROM history_kleague WHERE ah_handicap IS NULL\").fetchone()[0]}')

# 执行迁移
main_c.execute("""
    UPDATE history_kleague
    SET 
        ah_handicap = h.ah_handicap,
        ah_home_odds = h.ah_home_odds,
        ah_away_odds = h.ah_away_odds,
        odd_home = h.odd_home,
        odd_draw = h.odd_draw,
        odd_away = h.odd_away,
        p_over_25 = h.p_over_25,
        p_under_25 = h.p_under_25
    FROM history_kleague m
    INNER JOIN matches h 
        ON m.home_team = h.home_team 
        AND m.away_team = h.away_team
        AND m.match_date = h.match_date
    WHERE m.ah_handicap IS NULL
""")
updated = main_c.rowcount
main_db.commit()
print(f'更新了 {updated} 条记录')

# 6. 验证结果
print('\n【5. 验证结果】')
main_c.execute("SELECT COUNT(*) FROM history_kleague WHERE ah_handicap IS NOT NULL")
print(f'现在有亚盘数据的比赛: {main_c.fetchone()[0]}')

main_c.execute("SELECT COUNT(*) FROM history_kleague WHERE odd_home IS NOT NULL")
print(f'现在有欧赔数据的比赛: {main_c.fetchone()[0]}')

# 7. 显示示例数据
print('\n【6. 示例数据】')
main_c.execute("""
    SELECT season, match_date, home_team, away_team, home_score, away_score,
           ah_handicap, ah_home_odds, ah_away_odds,
           odd_home, odd_draw, odd_away
    FROM history_kleague 
    WHERE ah_handicap IS NOT NULL AND odd_home IS NOT NULL
    LIMIT 3
""")
for row in main_c.fetchall():
    print(f'  {row[1]} {row[2]} vs {row[3]}: {row[5]}-{row[6]}')
    print(f'    亚盘: {row[7]} (主{row[8]}/客{row[9]})')
    print(f'    欧赔: 胜{row[10]} 平{row[11]} 负{row[12]}')

history_db.close()
main_db.close()

print('\n迁移完成!')
