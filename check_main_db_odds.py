# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('backend/football_prediction_v2.db')
c = conn.cursor()

print('=== 主数据库 football_prediction_v2.db 的 history_kleague 表 ===')
c.execute("PRAGMA table_info(history_kleague)")
cols = [col[1] for col in c.fetchall()]
print(f'字段数: {len(cols)}')
print()

# 检查赔率相关字段
odds_cols = [c for c in cols if any(k in c.lower() for k in ['odds', 'hdcp', 'handicap', 'ah_', 'ou_', 'euro', 'win', '赔', '亚', '欧'])]
print(f'赔率相关字段: {odds_cols if odds_cols else "❌ 无"}')

# 检查数据量
c.execute("SELECT COUNT(*) FROM history_kleague")
total = c.fetchone()[0]
print(f'\n总比赛数: {total}')

# 检查有赔率数据的比赛
c.execute("SELECT COUNT(*) FROM history_kleague WHERE ah_handicap IS NOT NULL")
with_ah = c.fetchone()[0]
print(f'有亚盘数据: {with_ah} ({with_ah/total*100:.1f}%)')

c.execute("SELECT COUNT(*) FROM history_kleague WHERE odd_home IS NOT NULL")
with_euro = c.fetchone()[0]
print(f'有欧赔数据: {with_euro} ({with_euro/total*100:.1f}%)')

# 示例数据
print()
print('=== 示例：有赔率数据的比赛 ===')
c.execute("""
    SELECT season, match_date, home_team, away_team, home_score, away_score,
           ah_handicap, ah_home_odds, ah_away_odds,
           odd_home, odd_draw, odd_away,
           p_over_25, p_under_25
    FROM history_kleague 
    WHERE ah_handicap IS NOT NULL AND odd_home IS NOT NULL
    LIMIT 3
""")
if c.description:
    cols = [d[0] for d in c.description]
    print(f'字段: {cols}')
    for row in c.fetchall():
        print(row)

conn.close()
