"""
数据库迁移脚本 - 添加冷门发现规则字段
"""
import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

def migrate():
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 检查表是否存在
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='league_configs'")
    result = cursor.fetchone()
    
    if not result:
        print("表 league_configs 不存在，需要先创建表")
        conn.close()
        return False
    
    # 检查现有字段
    cursor.execute("PRAGMA table_info(league_configs)")
    columns = [col[1] for col in cursor.fetchall()]
    print("现有字段:", columns)
    
    # 添加缺失的字段
    new_fields = [
        ('value_bet_rules', 'TEXT DEFAULT "[]"'),
        ('cold_surprise_rules', 'TEXT DEFAULT "[]"'),
        ('trap_rules', 'TEXT DEFAULT "[]"'),
        ('enable_cold_surprise', 'INTEGER DEFAULT 1'),
        ('enable_value_bet', 'INTEGER DEFAULT 1'),
        ('enable_trap_detection', 'INTEGER DEFAULT 1'),
    ]
    
    for field, dtype in new_fields:
        if field not in columns:
            try:
                cursor.execute(f'ALTER TABLE league_configs ADD COLUMN {field} {dtype}')
                print(f'添加字段: {field}')
            except Exception as e:
                print(f'添加字段 {field} 失败: {e}')
    
    conn.commit()
    conn.close()
    print('数据库更新完成')
    return True

if __name__ == '__main__':
    migrate()
