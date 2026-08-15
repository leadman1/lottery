import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

# 查看所有规则
c.execute("SELECT category, rule_key, rule_name, config_value, description FROM prediction_rules")
print("=" * 80)
print("All Rules in prediction_rules table")
print("=" * 80)

current_category = None
for r in c.fetchall():
    category, rule_key, rule_name, config_value, description = r
    if category != current_category:
        print(f"\n【{category}】")
        current_category = category
    print(f"  {rule_key}: {config_value}")

# 检查是否有 ELO 相关规则
c.execute("SELECT COUNT(*) FROM prediction_rules WHERE category LIKE '%ELO%' OR category LIKE '%elo%'")
elo_count = c.fetchone()[0]
print(f"\n{'=' * 80}")
print(f"ELO相关规则数量: {elo_count}")

conn.close()
