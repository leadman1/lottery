"""
分析瑞典超历史数据，设置冷门发现规则
"""
import sqlite3
import os
import json

# 数据库路径 - 需要找到瑞典超数据
db_paths = [
    'e:/AI编程/彩票系统V1.0（qoder）/database/瑞典历史数据2/swe.db',
    'e:/AI编程/彩票系统V1.0（qoder）/database/瑞典超/swe.db',
]

db_path = None
for p in db_paths:
    if os.path.exists(p):
        db_path = p
        break

if not db_path:
    # 搜索数据库
    import glob
    candidates = glob.glob('e:/AI编程/彩票系统V1.0（qoder）/**/*swe*.db', recursive=True)
    candidates += glob.glob('e:/AI编程/彩票系统V1.0（qoder）/**/*瑞典*.db', recursive=True)
    if candidates:
        db_path = candidates[0]
        print(f'找到数据库: {db_path}')
    else:
        print('未找到瑞典超数据库')
        exit()

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("=" * 60)
print("瑞典超历史数据分析")
print("=" * 60)

# 基本统计
cursor.execute('SELECT COUNT(*) FROM matches WHERE home_score IS NOT NULL')
total = cursor.fetchone()[0]
print(f"\n总比赛数: {total}")

# 检查是否有赔率数据
cursor.execute('SELECT COUNT(*) FROM odds')
odds_count = cursor.fetchone()[0]
print(f"赔率记录数: {odds_count}")

# 主胜/平/客胜统计
cursor.execute('''
    SELECT 
        SUM(CASE WHEN home_score > away_score THEN 1 ELSE 0 END) as home_wins,
        SUM(CASE WHEN home_score = away_score THEN 1 ELSE 0 END) as draws,
        SUM(CASE WHEN home_score < away_score THEN 1 ELSE 0 END) as away_wins
    FROM matches WHERE home_score IS NOT NULL
''')
hw, d, aw = cursor.fetchone()
print(f"\n基本结果分布:")
print(f"  主胜: {hw} ({hw/total*100:.1f}%)")
print(f"  平局: {d} ({d/total*100:.1f}%)")
print(f"  客胜: {aw} ({aw/total*100:.1f}%)")

# 按赔率区间分析
print("\n" + "=" * 60)
print("赔率区间分析（主胜方向）")
print("=" * 60)

cursor.execute('''
    SELECT 
        CASE 
            WHEN o.home_win < 1.5 THEN '1.0-1.5'
            WHEN o.home_win < 2.0 THEN '1.5-2.0'
            WHEN o.home_win < 2.5 THEN '2.0-2.5'
            WHEN o.home_win < 3.0 THEN '2.5-3.0'
            WHEN o.home_win < 4.0 THEN '3.0-4.0'
            WHEN o.home_win < 5.0 THEN '4.0-5.0'
            ELSE '5.0+'
        END as odds_range,
        COUNT(*) as cnt,
        SUM(CASE WHEN m.home_score > m.away_score THEN 1 ELSE 0 END) * 1.0 / COUNT(*) as actual_rate,
        AVG(1.0 / o.home_win) as implied_rate
    FROM matches m
    JOIN odds o ON o.match_id = m.id
    WHERE m.home_score IS NOT NULL AND o.home_win IS NOT NULL
    GROUP BY odds_range
    ORDER BY odds_range
''')

print(f"\n{'赔率区间':<12} {'样本数':<8} {'实际胜率':<10} {'隐含概率':<10} {'偏差':<8}")
print("-" * 50)
for row in cursor.fetchall():
    odds_range, cnt, actual, implied = row
    deviation = actual - implied
    print(f"{odds_range:<12} {cnt:<8} {actual*100:>6.1f}%    {implied*100:>6.1f}%    {deviation*100:>+5.1f}%")

# 分析客胜价值
print("\n" + "=" * 60)
print("客胜(冷门)价值分析")
print("=" * 60)

cursor.execute('''
    SELECT 
        CASE 
            WHEN o.away_win < 3.0 THEN '2.0-3.0'
            WHEN o.away_win < 4.0 THEN '3.0-4.0'
            WHEN o.away_win < 5.0 THEN '4.0-5.0'
            WHEN o.away_win < 7.0 THEN '5.0-7.0'
            ELSE '7.0+'
        END as odds_range,
        COUNT(*) as cnt,
        SUM(CASE WHEN m.home_score < m.away_score THEN 1 ELSE 0 END) * 1.0 / COUNT(*) as actual_rate,
        AVG(1.0 / o.away_win) as implied_rate
    FROM matches m
    JOIN odds o ON o.match_id = m.id
    WHERE m.home_score IS NOT NULL AND o.away_win IS NOT NULL
    GROUP BY odds_range
    ORDER BY odds_range
''')

print(f"\n{'赔率区间':<12} {'样本数':<8} {'实际胜率':<10} {'隐含概率':<10} {'偏差':<8}")
print("-" * 50)
for row in cursor.fetchall():
    odds_range, cnt, actual, implied = row
    deviation = actual - implied
    symbol = "★" if deviation > 0.02 else ""
    print(f"{odds_range:<12} {cnt:<8} {actual*100:>6.1f}%    {implied*100:>6.1f}%    {deviation*100:>+5.1f}%  {symbol}")

# 分析平局价值
print("\n" + "=" * 60)
print("平局价值分析")
print("=" * 60)

cursor.execute('''
    SELECT 
        CASE 
            WHEN o.draw < 2.8 THEN '2.5-2.8'
            WHEN o.draw < 3.2 THEN '2.8-3.2'
            WHEN o.draw < 3.6 THEN '3.2-3.6'
            WHEN o.draw < 4.0 THEN '3.6-4.0'
            ELSE '4.0+'
        END as odds_range,
        COUNT(*) as cnt,
        SUM(CASE WHEN m.home_score = m.away_score THEN 1 ELSE 0 END) * 1.0 / COUNT(*) as actual_rate,
        AVG(1.0 / o.draw) as implied_rate
    FROM matches m
    JOIN odds o ON o.match_id = m.id
    WHERE m.home_score IS NOT NULL AND o.draw IS NOT NULL
    GROUP BY odds_range
    ORDER BY odds_range
''')

print(f"\n{'赔率区间':<12} {'样本数':<8} {'实际平率':<10} {'隐含概率':<10} {'偏差':<8}")
print("-" * 50)
for row in cursor.fetchall():
    odds_range, cnt, actual, implied = row
    deviation = actual - implied
    symbol = "★" if deviation > 0.02 else ""
    print(f"{odds_range:<12} {cnt:<8} {actual*100:>6.1f}%    {implied*100:>6.1f}%    {deviation*100:>+5.1f}%  {symbol}")

conn.close()
