import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 检查蔚山现代2009年到2024年的Elo变化
print("=== 蔚山现代 Elo 变化历程 ===")

seasons = ['2009', '2010', '2011', '2012', '2013', '2014', '2015', '2016', '2017', '2018', '2019', '2020', '2021', '2022', '2023', '2024']

for season in seasons:
    # 获取该赛季最后一场比赛后的Elo
    cursor.execute('''
        SELECT MAX(match_date), elo 
        FROM team_elo_round 
        WHERE league_code="K1" AND season=? AND team_name="蔚山现代"
        GROUP BY round_name
        ORDER BY MAX(match_date)
        LIMIT 1
    ''', (season,))
    result = cursor.fetchone()
    if result:
        print(f"  {season}赛季结束: Elo={result[1]:.1f}")

# 检查当前Elo
cursor.execute('SELECT elo_rating FROM team_elo_current WHERE league_code="K1" AND team_name="蔚山现代"')
result = cursor.fetchone()
if result:
    print(f"\n当前Elo: {result[0]:.1f}")

# 检查各赛季比赛数
print("\n=== 各赛季比赛数 ===")
cursor.execute('''
    SELECT season, COUNT(*) 
    FROM league_match 
    WHERE league_code="K1" AND status="finished"
    GROUP BY season
    ORDER BY season
''')
for row in cursor.fetchall():
    print(f"  {row[0]}: {row[1]}场")

conn.close()
