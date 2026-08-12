"""
数据库迁移脚本 - parlay_records 表添加每日2串1扩展字段

新增字段：
- bet_date: 投注日期（每日唯一）
- bet_mode: 资金模式 fixed/recovery
- round_id: 轮次编号
- round_index: 本轮第几单
- cumulative_loss: 投注时累计亏损
- round_result: 本轮结局 won/stop_loss/ongoing
"""
import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')


def migrate():
    if not os.path.exists(db_path):
        print(f"数据库不存在: {db_path}")
        return False

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 检查表是否存在
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='parlay_records'")
    if not cursor.fetchone():
        print("表 parlay_records 不存在，将由应用启动时自动创建（含新字段）")
        conn.close()
        return True

    # 检查现有字段
    cursor.execute("PRAGMA table_info(parlay_records)")
    columns = [col[1] for col in cursor.fetchall()]
    print("现有字段:", columns)

    new_fields = [
        ('bet_date', 'VARCHAR(10)'),
        ('bet_mode', 'VARCHAR(20)'),
        ('round_id', 'INTEGER'),
        ('round_index', 'INTEGER'),
        ('cumulative_loss', 'FLOAT DEFAULT 0'),
        ('round_result', 'VARCHAR(20)'),
    ]

    for field, dtype in new_fields:
        if field not in columns:
            try:
                cursor.execute(f'ALTER TABLE parlay_records ADD COLUMN {field} {dtype}')
                print(f"已添加字段: {field}")
            except Exception as e:
                print(f"添加字段 {field} 失败: {e}")
        else:
            print(f"字段已存在，跳过: {field}")

    # bet_date 索引（加速每日唯一性检查）
    try:
        cursor.execute("CREATE INDEX IF NOT EXISTS ix_parlay_records_bet_date ON parlay_records(bet_date)")
        print("已创建索引: ix_parlay_records_bet_date")
    except Exception as e:
        print(f"创建索引失败: {e}")

    conn.commit()
    conn.close()
    print("迁移完成")
    return True


if __name__ == '__main__':
    migrate()
