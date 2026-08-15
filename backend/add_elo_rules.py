# -*- coding: utf-8 -*-
"""
添加 ELO 配置规则到 prediction_rules 表
"""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

# ELO 配置规则
ELO_RULES = [
    # ELO 基础参数
    ('ELO基础参数', 'initial_elo', '初始Elo值', '1500.0', 
     '新球队或新赛季开始时的默认Elo值', '1500.0', 1),
    ('ELO基础参数', 'k_factor', '学习率K', '32.0', 
     '单场比赛Elo变化的放大系数', '32.0', 1),
    ('ELO基础参数', 'home_advantage', '主场优势', '50.0', 
     '主场球队相对于客场的Elo优势加成', '50.0', 1),
    ('ELO基础参数', 'min_elo', 'Elo下限', '1000.0', 
     'Elo值不会低于此下限', '1000.0', 1),
    ('ELO基础参数', 'max_elo', 'Elo上限', '2000.0', 
     'Elo值不会高于此上限', '2000.0', 1),
    
    # ELO 期望得分公式
    ('ELO期望公式', 'elo_formula', '期望得分公式', 
     '{"formula": "1/(1+10^((对手Elo-我方Elo-主场优势)/400))", "desc": "标准Elo期望公式"}',
     '计算期望得分：期望 = 1 / (1 + 10^((对手Elo - 我方Elo - 主场优势) / 400))',
     '{"formula": "1/(1+10^((对手Elo-我方Elo-主场优势)/400))"}', 1),
    
    # ELO 赛季回归参数
    ('ELO赛季回归', 'regression_anchor', '回归锚点', '1500.0',
     '赛季过渡时Elo回归的目标锚点', '1500.0', 1),
    ('ELO赛季回归', 'regression_factor', '回归系数', '0.90',
     '新Elo = 锚点 × (1-系数) + 旧Elo × 系数，系数0.9表示保留90%', '0.90', 1),
    ('ELO赛季回归', 'demotion_penalty', '降级惩罚系数', '0.95',
     '降级球队Elo × 此系数', '0.95', 1),
    ('ELO赛季回归', 'promotion_regression', '升级回归系数', '0.50',
     '升级球队向锚点回归50%', '0.50', 1),
    ('ELO赛季回归', 'new_team_regression', '新球队回归系数', '0.80',
     '新加入球队向锚点回归80%', '0.80', 1),
    
    # ELO 排名调整
    ('ELO排名调整', 'champion_bonus', '冠军加成', '50.0',
     '赛季末冠军Elo加成', '50.0', 1),
    ('ELO排名调整', 'top3_bonus', '前3加成', '30.0',
     '赛季末前3名Elo加成', '30.0', 1),
    ('ELO排名调整', 'top6_bonus', '前6加成', '15.0',
     '赛季末前6名Elo加成', '15.0', 1),
    ('ELO排名调整', 'relegation_penalty', '降级区惩罚', '-30.0',
     '降级区球队Elo惩罚', '-30.0', 1),
]

def add_elo_rules():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # 检查是否已有 ELO 规则
    c.execute("SELECT COUNT(*) FROM prediction_rules WHERE category = 'ELO基础参数'")
    existing = c.fetchone()[0]
    
    if existing > 0:
        print(f"ELO规则已存在 ({existing}条)，跳过添加")
        conn.close()
        return
    
    # 插入 ELO 规则
    for rule in ELO_RULES:
        c.execute('''
            INSERT INTO prediction_rules 
            (category, rule_key, rule_name, formula, description, config_value, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', rule)
    
    conn.commit()
    
    # 验证
    c.execute("SELECT COUNT(*) FROM prediction_rules WHERE category LIKE 'ELO%'")
    count = c.fetchone()[0]
    
    print(f"成功添加 {len(ELO_RULES)} 条 ELO 规则")
    print(f"当前 ELO 规则总数: {count}")
    
    # 显示所有 ELO 规则
    print("\n" + "=" * 60)
    print("ELO 配置规则列表")
    print("=" * 60)
    
    c.execute('''
        SELECT category, rule_key, config_value 
        FROM prediction_rules 
        WHERE category LIKE 'ELO%'
        ORDER BY category, rule_key
    ''')
    
    current_cat = None
    for r in c.fetchall():
        cat, key, val = r
        if cat != current_cat:
            print(f"\n【{cat}】")
            current_cat = cat
        print(f"  {key}: {val}")
    
    conn.close()

if __name__ == '__main__':
    add_elo_rules()
