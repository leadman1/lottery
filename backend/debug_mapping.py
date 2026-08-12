import sys
sys.path.insert(0, 'e:/AI编程/彩票系统V1.0（qoder）/backend')

# 从migrate_kleague_v2.py导入映射
import sqlite3
HISTORY_DB = 'e:/AI编程/彩票系统V1.0（qoder）/database/K联赛/kleague.db'

TEAM_NAME_MAP = {
    'Ulsan Hyundai': '蔚山现代',
    'Jeonbuk Hyundai': '全北现代',
    'Pohang Steelers': '浦项制铁',
    'FC Seoul': 'FC首尔',
    'Suwon Bluewings': '水原三星蓝翼',
    'Seoul FC': 'FC首尔',
    'Daegu FC': '大邱FC',
    'Incheon United': '仁川联',
    'Gangwon FC': '江原FC',
    'Seongnam Chunma': '城南FC',
    'Suwon City': '水原城',
    'Gimcheon Sangmu': '金泉尚武',
    'Gwangju FC': '光州FC',
    'Daejeon Citizen': '大田韩亚市民',
    'Jeju Utd': '济州联',
    'Gyeongnam': '庆南FC',
    'Jeonnam Dragons': '全南天龙',
    'Sangju Sangmu': '尚州尚武',
    'Anyang': '安养FC',
    'Bucheon': '富川FC1995',
    'Busan Park': '釜山IPark',
    'Daejon Citizen': '大田市民',
}

def get_chinese_name(english_name: str) -> str:
    if not english_name:
        return english_name
    return TEAM_NAME_MAP.get(english_name, english_name)

# 测试
conn = sqlite3.connect(HISTORY_DB)
conn.text_factory = str
cursor = conn.cursor()

cursor.execute("SELECT id, name_cn, name_en FROM teams LIMIT 5")
print("=== 历史数据库 ===")
for row in cursor.fetchall():
    team_id, name_cn, name_en = row
    chinese = get_chinese_name(name_en)
    print(f'id={team_id}, name_en={repr(name_en)}, mapped={repr(chinese)}')

conn.close()
