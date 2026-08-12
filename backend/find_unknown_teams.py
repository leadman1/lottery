import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
conn.text_factory = str
cursor = conn.cursor()

# 获取所有球队名称
cursor.execute('SELECT DISTINCT team_name FROM team_season_stats WHERE league_code="K1" ORDER BY team_name')
teams = cursor.fetchall()

print("=== 所有球队名称 ===")
known_teams = [
    "Ulsan Hyundai", "Jeonbuk Hyundai", "Pohang Steelers", "FC Seoul", 
    "Suwon Bluewings", "Seoul FC", "Daegu FC", "Incheon United", 
    "Gangwon FC", "Seongnam Chunma", "Suwon City", "Gimcheon Sangmu", 
    "Gwangju FC", "Daejeon Citizen", "Jeju Utd", "Gyeongnam", 
    "Jeonnam Dragons", "Sangju Sangmu", "Anyang", "Bucheon", 
    "Busan Park", "Daejon Citizen"
]

unknown = []
for t in teams:
    name = t[0]
    if name not in known_teams:
        unknown.append(name)
    print(f"  {name}")

print(f"\n共 {len(teams)} 支球队")
print(f"未知球队: {unknown}")

conn.close()
