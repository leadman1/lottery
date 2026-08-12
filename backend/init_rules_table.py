"""
初始化计算规则表
"""
import sqlite3
conn = sqlite3.connect('e:\\AI编程\\彩票系统V1.0（qoder）\\backend\\football_prediction_v2.db')
cursor = conn.cursor()

# 创建计算规则表
cursor.execute("""
CREATE TABLE IF NOT EXISTS prediction_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category VARCHAR(50) NOT NULL,
    rule_key VARCHAR(100) NOT NULL,
    rule_name VARCHAR(200) NOT NULL,
    formula TEXT,
    description TEXT,
    config_value TEXT,
    is_active INTEGER DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(category, rule_key)
)
""")

# 清空现有数据
cursor.execute("DELETE FROM prediction_rules")

# 插入计算规则
rules = [
    # ============ 三源融合 ============
    ('三源融合', 'three_source_weights', '三源权重分配',
     '最终概率 = Elo(30%) + 市场赔率(45%) + 泊松分布(25%)',
     'Elo概率权重30%，市场概率权重45%，泊松概率权重25%',
     '{"elo": 0.30, "market": 0.45, "poisson": 0.25}', 1),
    
    # ============ EV计算 ============
    ('EV计算', 'ev_formula', '期望值公式',
     'EV = 概率 × 赔率 - 1',
     'EV = P(win) × Odds - 1，EV>0表示价值投注',
     None, 1),
    
    ('EV计算', 'ev_confidence', 'EV加权置信度',
     '置信度 = min(概率 × (1 + max(EV, 0)), 1.0)',
     'EV>0时置信度加权，EV<0时只用概率作为置信度',
     None, 1),
    
    # ============ EV门禁 ============
    ('EV门禁', 'ev_gate_enabled', 'EV门禁开关',
     '置信度 >= 40% 且 0% < EV < 25%',
     '只有同时满足置信度和EV条件的预测才通过门禁',
     '{"enabled": true}', 1),
    
    ('EV门禁', 'min_confidence_threshold', '最低置信度阈值',
     '≥ 40%',
     '置信度必须达到40%以上才能通过EV门禁',
     '0.40', 1),
    
    ('EV门禁', 'min_ev_threshold', '最低EV阈值',
     '> 0%',
     'EV必须大于0%才视为有价值',
     '0.0', 1),
    
    ('EV门禁', 'max_ev_threshold', '最高EV阈值',
     '< 25%',
     'EV过高可能表示市场未察觉的风险，限制在25%以内',
     '0.25', 1),
    
    # ============ 冷门处理 ============
    ('冷门处理', 'cold_enabled', '冷门加权开关',
     '冷门EV>0时降低主方向置信度10%',
     '冷门方向有价值时作为警告信号，降低主方向置信度',
     '{"enabled": true}', 1),
    
    ('冷门处理', 'min_cold_prob', '冷门概率阈值',
     '≥ 20%',
     '冷门概率需达到20%以上才触发加权',
     '0.20', 1),
    
    ('冷门处理', 'min_cold_ev', '冷门EV阈值',
     '> 0%',
     '冷门方向的EV需大于0才视为有价值',
     '0.0', 1),
    
    ('冷门处理', 'cold_penalty', '冷门置信度惩罚',
     '-10%',
     '触发冷门加权时，主方向置信度降低10%',
     '0.10', 1),
    
    # ============ 预测方向选择 ============
    ('预测方向', 'direction_select', '方向选择策略',
     '选择EV最优方向（非概率最高）',
     '基于EV门禁理念，选择期望值最优的方向，而非概率最高的',
     '{"strategy": "max_ev"}', 1),
    
    # ============ 推荐星级 ============
    ('推荐星级', 'star_calculation', '星级计算规则',
     '基于置信度: ≥70%→5星, ≥50%→4星, ≥30%→3星',
     '5星:极高置信度 4星:高置信度 3星:中置信度',
     '{"five_star": 0.70, "four_star": 0.50, "three_star": 0.30}', 1),
    
    # ============ 修正层 ============
    ('修正层', 'head_to_head', '交锋修正',
     '历史对战记录调整',
     '根据两队历史交锋战绩调整概率权重',
     None, 1),
    
    ('修正层', 'injury_adjustment', '伤停修正',
     '主力球员缺阵影响',
     '根据伤停情况调整主客队实力评估',
     None, 1),
]

for rule in rules:
    cursor.execute("""
        INSERT INTO prediction_rules (category, rule_key, rule_name, formula, description, config_value, is_active)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, rule)

conn.commit()
print(f'已插入 {len(rules)} 条计算规则')

# 验证
cursor.execute("SELECT category, COUNT(*) FROM prediction_rules GROUP BY category")
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1]}条')

conn.close()
