import sqlite3
import pandas as pd
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def _parse_handicap(handicap_str):
    """Parse handicap string to numeric value"""
    if not handicap_str or handicap_str == 'nan':
        return None
    mapping = {
        '受让球半/两球': -1.75, '受让两球': -2.0, '受让两球/两球半': -2.25,
        '受让一球/球半': -1.25, '受让一球': -1.0,
        '受让半球/一球': -0.75, '受让半球': -0.5,
        '受让平手/半球': -0.25, '平手': 0.0, '平手/半球': 0.25,
        '半球/一球': 0.75, '半球': 0.5,
        '一球/球半': 1.25, '一球': 1.0,
        '球半/两球': 1.75, '球半': 1.5,
        '两球': 2.0, '两球/两球半': 2.25,
        '两球半': 2.5, '两球半/三球': 2.75,
        '三球': 3.0, '三球/三球半': 3.25
    }
    return mapping.get(handicap_str, None)

# File paths
excel_path = r'c:/Users/Administrator/WorkBuddy/20260524112247/解放者杯_数据总表_2020-2026.xlsx'
db_path = r"e:\AI编程\彩票系统V1.0（qoder）\database\解放者杯\ucl.db"

print("Reading Excel file...")
df = pd.read_excel(excel_path)
print(f"Excel rows: {len(df)}")

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Delete existing data
cursor.execute("DELETE FROM matches")
conn.commit()

print("Importing data with correct field mapping...")

success_count = 0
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
        
        # European odds
        eu_start_home = float(row['欧初_胜']) if pd.notna(row['欧初_胜']) else None
        eu_start_draw = float(row['欧初_平']) if pd.notna(row['欧初_平']) else None
        eu_start_away = float(row['欧初_负']) if pd.notna(row['欧初_负']) else None
        
        # Asian handicap
        handicap_str = str(row['澳初_盘口']) if pd.notna(row['澳初_盘口']) else None
        ah_handicap = _parse_handicap(handicap_str)
        
        # Asian handicap odds
        au_start_home_odds = float(row['澳初_上盘水']) if pd.notna(row['澳初_上盘水']) else None
        au_start_away_odds = float(row['澳初_下盘水']) if pd.notna(row['澳初_下盘水']) else None
        
        cursor.execute("""
            INSERT INTO matches (
                season, stage_type, stage, match_date, match_time,
                home_team, away_team, home_team_en, away_team_en,
                score_full, score_half, score_check,
                eu_company, eu_start_home, eu_start_draw, eu_start_away,
                au_start_handicap, au_start_home_odds, au_start_away_odds, au_start_time,
                eu_end_home, eu_end_draw, eu_end_away,
                au_end_handicap, au_end_home_odds, au_end_away_odds,
                ht_result, score_home, score_away, p_over_25, p_under_25,
                odd_home, odd_draw, odd_away,
                ah_handicap, ah_home_odds, ah_away_odds
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
            str(row['欧赔_公司']) if pd.notna(row['欧赔_公司']) else None,
            eu_start_home, eu_start_draw, eu_start_away,
            handicap_str,
            au_start_home_odds, au_start_away_odds,
            str(row['澳初_时间']) if pd.notna(row['澳初_时间']) else None,
            float(row['欧终_胜']) if pd.notna(row['欧终_胜']) else None,
            float(row['欧终_平']) if pd.notna(row['欧终_平']) else None,
            float(row['欧终_负']) if pd.notna(row['欧终_负']) else None,
            str(row['澳终_盘口']) if pd.notna(row['澳终_盘口']) else None,
            float(row['澳终_上盘水']) if pd.notna(row['澳终_上盘水']) else None,
            float(row['澳终_下盘水']) if pd.notna(row['澳终_下盘水']) else None,
            ht_result,
            score_home,
            score_away,
            p_over_25,
            p_under_25,
            eu_start_home, eu_start_draw, eu_start_away,
            ah_handicap, au_start_home_odds, au_start_away_odds
        ))
        success_count += 1
    except Exception as e:
        if success_count < 3:
            print(f"Error at row {idx}: {e}")

conn.commit()

# Verify
print(f"\nImported {success_count} matches")

cursor.execute("SELECT COUNT(*) FROM matches WHERE odd_home IS NOT NULL")
print(f"Matches with EU odds (odd_home): {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM matches WHERE ah_handicap IS NOT NULL")
print(f"Matches with Asian handicap (ah_handicap): {cursor.fetchone()[0]}")

# Sample
print("\nSample matches:")
cursor.execute("""
    SELECT home_team, away_team, odd_home, odd_draw, odd_away, ah_handicap, ah_home_odds, ah_away_odds
    FROM matches WHERE odd_home IS NOT NULL LIMIT 5
""")
for row in cursor.fetchall():
    print(f"  {row[0]} vs {row[1]}: {row[2]}-{row[3]}-{row[4]}, AH: {row[5]} @ {row[6]}/{row[7]}")

conn.close()
print("\nDone!")
