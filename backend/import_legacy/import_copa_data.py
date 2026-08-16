import sqlite3
import pandas as pd
import os

# Excel file path
excel_path = r'c:/Users/Administrator/WorkBuddy/20260524112247/解放者杯_数据总表_2020-2026.xlsx'

# Database path
db_dir = r"e:\AI编程\彩票系统V1.0（qoder）\database\解放者杯"
db_path = os.path.join(db_dir, "ucl.db")

# Create directory
os.makedirs(db_dir, exist_ok=True)

# Read Excel
print("Reading Excel file...")
df = pd.read_excel(excel_path)
print(f"Loaded {len(df)} rows")

# Connect to database
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Create table
cursor.execute("DROP TABLE IF EXISTS matches")
cursor.execute("""
CREATE TABLE matches (
    match_id INTEGER PRIMARY KEY AUTOINCREMENT,
    season TEXT,
    stage_type TEXT,
    stage TEXT,
    group_name TEXT,
    round_num TEXT,
    two_leg_total TEXT,
    match_date TEXT,
    match_time TEXT,
    home_team TEXT,
    away_team TEXT,
    home_team_en TEXT,
    away_team_en TEXT,
    score_full TEXT,
    score_half TEXT,
    score_check TEXT,
    source_check TEXT,
    au_start_handicap TEXT,
    au_start_home_odds REAL,
    au_start_away_odds REAL,
    au_start_time TEXT,
    au_end_handicap TEXT,
    au_end_home_odds REAL,
    au_end_away_odds REAL,
    eu_company TEXT,
    eu_start_home REAL,
    eu_start_draw REAL,
    eu_start_away REAL,
    eu_end_home REAL,
    eu_end_draw REAL,
    eu_end_away REAL,
    jc_start_odds TEXT,
    jc_end_odds TEXT,
    jc_start_handicap_odds TEXT,
    jc_end_handicap_odds TEXT,
    odd_home REAL,
    odd_draw REAL,
    odd_away REAL,
    ah_handicap REAL,
    ah_home_odds REAL,
    ah_away_odds REAL,
    ht_result TEXT,
    extra_field1 TEXT,
    extra_field2 TEXT,
    score_home INTEGER,
    score_away INTEGER,
    p_over_25 INTEGER,
    p_under_25 INTEGER
)
""")

# Create leagues table
cursor.execute("""
CREATE TABLE IF NOT EXISTS leagues (
    league_id INTEGER PRIMARY KEY,
    league_name TEXT,
    league_name_en TEXT,
    country TEXT
)
""")

# Insert league data
cursor.execute("""
INSERT OR REPLACE INTO leagues (league_id, league_name, league_name_en, country)
VALUES (1, '解放者杯', 'Copa Libertadores', 'South America')
""")

# Import data
print("Importing data...")
success_count = 0
error_count = 0

for idx, row in df.iterrows():
    try:
        # Parse score
        score_full = str(row['全场比分']) if pd.notna(row['全场比分']) else None
        score_home = None
        score_away = None
        if score_full and '-' in score_full:
            try:
                parts = score_full.split('-')
                score_home = int(parts[0])
                score_away = int(parts[1])
            except:
                pass
        
        # Half-time score
        score_half = str(row['半场比分']) if pd.notna(row['半场比分']) else None
        
        # Match result
        ht_result = None
        if score_home is not None and score_away is not None:
            if score_home > score_away:
                ht_result = 'H'
            elif score_home < score_away:
                ht_result = 'A'
            else:
                ht_result = 'D'
        
        # Over/Under
        total_goals = (score_home or 0) + (score_away or 0)
        p_over_25 = 1 if total_goals > 2 else 0
        p_under_25 = 1 if total_goals <= 2 else 0
        
        cursor.execute("""
            INSERT INTO matches (
                season, stage_type, stage, match_date, match_time,
                home_team, away_team, home_team_en, away_team_en,
                score_full, score_half, score_check,
                au_start_handicap, au_start_home_odds, au_start_away_odds, au_start_time,
                au_end_handicap, au_end_home_odds, au_end_away_odds,
                eu_company, eu_start_home, eu_start_draw, eu_start_away,
                eu_end_home, eu_end_draw, eu_end_away,
                jc_start_odds, jc_end_odds, jc_start_handicap_odds, jc_end_handicap_odds,
                ht_result, score_home, score_away, p_over_25, p_under_25
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            str(row['赛季']),
            str(row['轮次']) if pd.notna(row['轮次']) else None,
            str(row['轮次']) if pd.notna(row['轮次']) else None,
            str(row['比赛日期']) if pd.notna(row['比赛日期']) else None,
            str(row['开赛时间']) if pd.notna(row['开赛时间']) else None,
            str(row['主队']) if pd.notna(row['主队']) else None,
            str(row['客队']) if pd.notna(row['客队']) else None,
            str(row['主队(英)']) if pd.notna(row['主队(英)']) else None,
            str(row['客队(英)']) if pd.notna(row['客队(英)']) else None,
            score_full,
            score_half,
            str(row['比分校验']) if pd.notna(row['比分校验']) else None,
            str(row['澳初_盘口']) if pd.notna(row['澳初_盘口']) else None,
            float(row['澳初_上盘水']) if pd.notna(row['澳初_上盘水']) else None,
            float(row['澳初_下盘水']) if pd.notna(row['澳初_下盘水']) else None,
            str(row['澳初_时间']) if pd.notna(row['澳初_时间']) else None,
            str(row['澳终_盘口']) if pd.notna(row['澳终_盘口']) else None,
            float(row['澳终_上盘水']) if pd.notna(row['澳终_上盘水']) else None,
            float(row['澳终_下盘水']) if pd.notna(row['澳终_下盘水']) else None,
            str(row['欧赔_公司']) if pd.notna(row['欧赔_公司']) else None,
            float(row['欧初_胜']) if pd.notna(row['欧初_胜']) else None,
            float(row['欧初_平']) if pd.notna(row['欧初_平']) else None,
            float(row['欧初_负']) if pd.notna(row['欧初_负']) else None,
            float(row['欧终_胜']) if pd.notna(row['欧终_胜']) else None,
            float(row['欧终_平']) if pd.notna(row['欧终_平']) else None,
            float(row['欧终_负']) if pd.notna(row['欧终_负']) else None,
            str(row['竞彩_初赔(胜平负)']) if pd.notna(row['竞彩_初赔(胜平负)']) else None,
            str(row['竞彩_终赔(胜平负)']) if pd.notna(row['竞彩_终赔(胜平负)']) else None,
            str(row['竞彩_初赔(让球胜负平)']) if pd.notna(row['竞彩_初赔(让球胜负平)']) else None,
            str(row['竞彩_终赔(让球胜负平)']) if pd.notna(row['竞彩_终赔(让球胜负平)']) else None,
            ht_result,
            score_home,
            score_away,
            p_over_25,
            p_under_25
        ))
        success_count += 1
    except Exception as e:
        error_count += 1
        if error_count <= 5:
            print(f"Error at row {idx}: {e}")

conn.commit()

# Verify
cursor.execute("SELECT COUNT(*) FROM matches")
count = cursor.fetchone()[0]
print(f"\nImported {count} matches, {error_count} errors")

cursor.execute("SELECT season, COUNT(*) FROM matches GROUP BY season ORDER BY season")
print("\nMatches by season:")
for row in cursor.fetchall():
    print(f"  {row[0]}: {row[1]} matches")

conn.close()
print(f"\nDone! Database saved to: {db_path}")
