"""
创建EV门禁配置表
"""
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 创建配置表
cursor.execute('''
CREATE TABLE IF NOT EXISTS prediction_config (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    config_key VARCHAR(50) UNIQUE NOT NULL,
    config_value TEXT NOT NULL,
    description TEXT,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
)
''')

# 插入默认配置
default_configs = [
    ('min_confidence_threshold', '0.40', '最低置信度门槛（通过EV门禁需要置信度>=此值）'),
    ('min_ev_threshold', '0.0', '最低EV门槛（通过门禁需要EV>此值）'),
    ('max_ev_threshold', '0.25', '最高EV上限（避免过度追逐高赔率，EV需<此值）'),
    ('min_cold_prob', '0.20', '冷门推荐最低概率'),
    ('min_cold_ev', '0.0', '冷门推荐最低EV'),
]

for key, value, desc in default_configs:
    cursor.execute('''
        INSERT OR REPLACE INTO prediction_config (config_key, config_value, description)
        VALUES (?, ?, ?)
    ''', (key, value, desc))

conn.commit()

# 验证
cursor.execute('SELECT * FROM prediction_config')
print('EV门禁配置表内容:')
print('ID  配置键                     值       说明')
print('-' * 70)
for row in cursor.fetchall():
    print(f'{row[0]:<3} {row[1]:<25} {row[2]:<8} {row[3]}')

conn.close()
print('\n配置表创建成功!')
