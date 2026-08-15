import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print('=' * 70)
print('Database Structure Report')
print('=' * 70)

# 获取所有表
c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")
tables = [t[0] for t in c.fetchall()]

# 分类统计
categories = {
    'History': [],
    'ELO': [],
    'Teams': [],
    'Matches': [],
    'Predictions': [],
    'Betting': [],
    'Config': [],
    'Other': []
}

for table_name in tables:
    c.execute(f"SELECT COUNT(*) FROM {table_name}")
    count = c.fetchone()[0]
    
    if 'history_' in table_name:
        categories['History'].append((table_name, count))
    elif 'elo' in table_name.lower():
        categories['ELO'].append((table_name, count))
    elif 'team' in table_name.lower():
        categories['Teams'].append((table_name, count))
    elif table_name in ['matches', 'league_matches']:
        categories['Matches'].append((table_name, count))
    elif 'prediction' in table_name.lower():
        categories['Predictions'].append((table_name, count))
    elif 'bet' in table_name.lower():
        categories['Betting'].append((table_name, count))
    elif 'config' in table_name.lower() or 'rule' in table_name.lower():
        categories['Config'].append((table_name, count))
    else:
        categories['Other'].append((table_name, count))

# 打印报告
total_records = 0

print('\n### Database: football_prediction_v2.db')
print(f'Location: {DB_PATH}\n')

for category, tables in categories.items():
    if tables:
        print(f'## {category} ({len(tables)} tables)')
        print('-' * 50)
        for table_name, count in tables:
            print(f'  {table_name:<35} {count:>10,} records')
            total_records += count
        print()

print('=' * 70)
print(f'Total Tables: {len(tables)}')
print(f'Total Records: {total_records:,}')
print('=' * 70)

# 数据库文件大小
import os
db_size = os.path.getsize(DB_PATH)
print(f'\nDatabase Size: {db_size / 1024 / 1024:.2f} MB')

conn.close()
