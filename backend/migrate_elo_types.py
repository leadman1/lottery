import sqlite3

conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 检查表是否存在
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [t[0] for t in cursor.fetchall()]
print('数据库中的表:', tables)

# 检查teams表结构
cursor.execute("PRAGMA table_info(teams)")
columns = cursor.fetchall()
print('\nteams表字段:')
for col in columns:
    print('  ', col[1], '-', col[2])

existing = [c[1] for c in columns]

# 添加新字段
if 'elo_rating_league' in existing:
    print('\nelo_rating_league 已存在')
else:
    print('\n添加 elo_rating_league...')
    cursor.execute('ALTER TABLE teams ADD COLUMN elo_rating_league FLOAT DEFAULT 1500.0')
    print('完成')

if 'elo_rating_cup' in existing:
    print('elo_rating_cup 已存在')
else:
    print('添加 elo_rating_cup...')
    cursor.execute('ALTER TABLE teams ADD COLUMN elo_rating_cup FLOAT DEFAULT 1500.0')
    print('完成')

# 检查 team_elo_history 表
if 'team_elo_history' in tables:
    cursor.execute("PRAGMA table_info(team_elo_history)")
    columns2 = cursor.fetchall()
    print('\nteam_elo_history表字段:')
    for col in columns2:
        print('  ', col[1], '-', col[2])

    existing2 = [c[1] for c in columns2]
    if 'competition_type' in existing2:
        print('\ncompetition_type 已存在')
    else:
        print('\n添加 competition_type...')
        cursor.execute("ALTER TABLE team_elo_history ADD COLUMN competition_type VARCHAR(20) DEFAULT 'all'")
        print('完成')
else:
    print('\nteam_elo_history 表不存在')

conn.commit()
conn.close()
print('\n迁移完成!')
