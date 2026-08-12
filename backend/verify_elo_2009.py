# -*- coding: utf-8 -*-
import sqlite3
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

print("=== 2009赛季各轮Elo变化 ===\n")

# 检查蔚山现代在2009赛季的Elo变化
cursor.execute('''
    SELECT round_number, round_name, elo
    FROM team_elo_round
    WHERE league_code="K1" AND season="2009" AND team_name="蔚山现代"
    ORDER BY round_number
    LIMIT 10
''')
print("蔚山现代 2009赛季 Elo变化:")
for row in cursor.fetchall():
    print(f"  第{row[0]}轮: Elo={row[2]:.1f}")

# 检查全北现代
cursor.execute('''
    SELECT round_number, round_name, elo
    FROM team_elo_round
    WHERE league_code="K1" AND season="2009" AND team_name="全北现代"
    ORDER BY round_number
    LIMIT 10
''')
print("\n全北现代 2009赛季 Elo变化:")
for row in cursor.fetchall():
    print(f"  第{row[0]}轮: Elo={row[2]:.1f}")

# 检查2009赛季最后几轮
cursor.execute('''
    SELECT round_number, team_name, elo
    FROM team_elo_round
    WHERE league_code="K1" AND season="2009"
    ORDER BY round_number DESC, elo DESC
    LIMIT 10
''')
print("\n2009赛季最终Elo排名:")
for row in cursor.fetchall():
    print(f"  第{row[0]}轮: {row[1]} = {row[2]:.1f}")

# 检查2010赛季蔚山现代的起始Elo
cursor.execute('''
    SELECT round_number, elo
    FROM team_elo_round
    WHERE league_code="K1" AND season="2010" AND team_name="蔚山现代"
    ORDER BY round_number
    LIMIT 3
''')
print("\n蔚山现代 2010赛季起始Elo:")
for row in cursor.fetchall():
    print(f"  第{row[0]}轮: Elo={row[1]:.1f}")

conn.close()
