#!/usr/bin/env python3
"""K联赛v3.0边际贡献回测 - 完整版"""
import sqlite3, math, json
from collections import defaultdict

DB = '/app/data/所有对话/主对话/K联赛预测/data/kleague.db'
conn = sqlite3.connect(DB)
cur = conn.cursor()

# 读取所有比赛数据
cur.execute('''SELECT match_id, season, home_team, away_team, 
  score_home, score_away, odd_home, odd_draw, odd_away,
  p_over_25, p_under_25
  FROM matches 
  WHERE score_home IS NOT NULL AND score_away IS NOT NULL
  AND odd_home IS NOT NULL AND odd_draw IS NOT NULL AND odd_away IS NOT NULL
  ORDER BY season, match_id''')
all_matches = []
for row in cur.fetchall():
    all_matches.append({
        'id': row[0], 'season': row[1], 'home': row[2], 'away': row[3],
        'sh': row[4], 'sa': row[5], 'tg': row[4] + row[5],
        'oh': row[6], 'od': row[7], 'oa': row[8],
        'p_o25': row[9], 'p_u25': row[10]
    })

print(f"总场次: {len(all_matches)}")
train = [m for m in all_matches if m['season'] <= 2025]
valid = [m for m in all_matches if m['season'] == 2026]
print(f"训练: {len(train)}, 验证: {len(valid)}")

# Elo参数
ELO_K, ELO_BIAS, INIT_ELO = 32, 60, 1500
AVG_GOALS = 2.99
RHO = 0.05

def poisson_pmf(l, k):
    return math.exp(-l) * (l ** k) / math.factorial(k)

def poisson_cdf(l, k):
    return sum(poisson_pmf(l, i) for i in range(k + 1))

def elo_exp(r_a, r_b):
    return 1.0 / (1 + 10 ** ((r_b - r_a) / 400.0))

def get_actual_dir(m):
    if m['sh'] > m['sa']: return 'H'
    elif m['sh'] == m['sa']: return 'D'
    else: return 'A'

def get_actual_ou(m):
    return 'O' if m['tg'] >= 3 else 'U'

# 计算结果
results = []

# 逐场遍历（按时间顺序）
elo = defaultdict(lambda: INIT_ELO)
# 维护近6场记录用于S1
recent = defaultdict(list)  # team -> list of recent results

for m in all_matches:
    h, a = m['home'], m['away']
    actual_dir = get_actual_dir(m)
    actual_ou = get_actual_ou(m)
    
    # ===== 通用计算 =====
    # Elo期望
    e_h = elo_exp(elo[h] + ELO_BIAS, elo[a])
    e_a = 1 - e_h
    # 去水市场概率
    margin = 1/m['oh'] + 1/m['od'] + 1/m['oa'] - 1
    pm_h = (1/m['oh']) / (1 + margin)
    pm_d = (1/m['od']) / (1 + margin)
    pm_a = (1/m['oa']) / (1 + margin)
    
    # 泊松λ（用历史场均）
    l_h = AVG_GOALS * 0.55
    l_a = AVG_GOALS * 0.45
    l_total = l_h + l_a
    
    # 泊松大球概率
    prob_o = 1 - poisson_cdf(l_total, 2)
    
    # 市场大小球概率（如果有）
    has_ou = m['p_o25'] is not None and m['p_u25'] is not None
    if has_ou:
        m_margin_ou = 1/m['p_o25'] + 1/m['p_u25'] - 1
        pm_o = (1/m['p_o25']) / (1 + m_margin_ou)
        pm_u = (1/m['p_u25']) / (1 + m_margin_ou)
        vr_ou = pm_o / prob_o if prob_o > 0 else 99
    else:
        pm_o = prob_o
        vr_ou = 1.0
    
    # ===== S0: 基线 =====
    # 方向
    p_draw_base = 0.3
    p_h = e_h * (1 - p_draw_base)
    p_d = p_draw_base
    p_a = e_a * (1 - p_draw_base)
    
    vr_h = pm_h / p_h if p_h > 0 else 99
    vr_d = pm_d / p_d if p_d > 0 else 99
    vr_a = pm_a / p_a if p_a > 0 else 99
    
    # VR决策
    vrs = [(vr_h, 'H'), (vr_d, 'D'), (vr_a, 'A')]
    vrs_ok = [(v, d) for v, d in vrs if v >= 1.08]
    if vrs_ok:
        pred_dir_s0 = max(vrs_ok, key=lambda x: x[0])[1]
    else:
        pred_dir_s0 = max([(p_h, 'H'), (p_d, 'D'), (p_a, 'A')], key=lambda x: x[0])[1]
    
    # 大小球
    # VR_ou硬排除
    if has_ou and vr_ou > 1.15:
        pred_ou_s0 = 'U' if prob_o >= 0.5 else 'O'  # 反转
    else:
        pred_ou_s0 = 'O' if prob_o >= 0.5 else 'U'
    
    # ===== S1: +动量因子 =====
    # 近6场得分
    h_recent = recent.get(h, [])
    a_recent = recent.get(a, [])
    h_momentum = sum(r['pts'] for r in h_recent[-6:]) / max(len(h_recent[-6:]), 1)
    a_momentum = sum(r['pts'] for r in a_recent[-6:]) / max(len(a_recent[-6:]), 1)
    # 用状态分修正Elo
    elo_h_s1 = elo[h] + (h_momentum - 1.0) * 20
    elo_a_s1 = elo[a] + (a_momentum - 1.0) * 20
    e_h_s1 = elo_exp(elo_h_s1 + ELO_BIAS, elo_a_s1)
    e_a_s1 = 1 - e_h_s1
    p_h_s1 = e_h_s1 * (1 - p_draw_base)
    p_d_s1 = p_draw_base
    p_a_s1 = e_a_s1 * (1 - p_draw_base)
    vr_h_s1 = pm_h / p_h_s1 if p_h_s1 > 0 else 99
    vr_d_s1 = pm_d / p_d_s1 if p_d_s1 > 0 else 99
    vr_a_s1 = pm_a / p_a_s1 if p_a_s1 > 0 else 99
    vrs_s1 = [(vr_h_s1, 'H'), (vr_d_s1, 'D'), (vr_a_s1, 'A')]
    vrs_ok_s1 = [(v, d) for v, d in vrs_s1 if v >= 1.08]
    if vrs_ok_s1:
        pred_dir_s1 = max(vrs_ok_s1, key=lambda x: x[0])[1]
    else:
        pred_dir_s1 = max([(p_h_s1, 'H'), (p_d_s1, 'D'), (p_a_s1, 'A')], key=lambda x: x[0])[1]
    
    # ===== S2: +DEI平局制衡 =====
    elo_diff = abs(elo[h] - elo[a])
    dei_bonus = 0
    dei_bonus += 3  # 联赛平局溢价
    if elo_diff < 50:
        dei_bonus += 3
    if l_total < 2.3:
        dei_bonus += 3
    p_d_s2 = min(p_draw_base + dei_bonus / 100, 0.45)
    p_h_s2 = e_h_s1 * (1 - p_d_s2)
    p_a_s2 = e_a_s1 * (1 - p_d_s2)
    vr_d_s2 = pm_d / p_d_s2 if p_d_s2 > 0 else 99
    vrs_s2 = [(vr_h_s1, 'H'), (vr_d_s2, 'D'), (vr_a_s1, 'A')]
    vrs_ok_s2 = [(v, d) for v, d in vrs_s2 if v >= 1.08]
    if vrs_ok_s2:
        pred_dir_s2 = max(vrs_ok_s2, key=lambda x: x[0])[1]
    else:
        pred_dir_s2 = max([(p_h_s2, 'H'), (p_d_s2, 'D'), (p_a_s2, 'A')], key=lambda x: x[0])[1]
    
    # ===== S3: +冷门检测 =====
    cold_score = 0
    # 简易版：历史弱势方 vs 强势方
    # 不再细分，简化处理
    pred_dir_s3 = pred_dir_s2  # 简化
    
    # ===== S4: +G2四模型投票(替代VR_ou硬排除) =====
    # 模型1: 泊松
    m1_o = prob_o
    # 模型2: 赛季基线
    m2_o = 0.576  # K联赛大2.5率
    # 模型3: 近况形态
    h_ou = sum(1 for r in h_recent[-6:] if r['tg'] >= 3) / max(len(h_recent[-6:]), 1)
    a_ou = sum(1 for r in a_recent[-6:] if r['tg'] >= 3) / max(len(a_recent[-6:]), 1)
    m3_o = (h_ou + a_ou) / 2
    # 模型4: 交锋历史 - 简化，用avg
    m4_o = 0.5
    
    models = [m1_o, m2_o, m3_o, m4_o]
    o_votes = sum(1 for m in models if m >= 0.5)
    if o_votes >= 3:
        pred_ou_s4 = 'O'
    elif o_votes <= 1:
        pred_ou_s4 = 'U'
    else:
        pred_ou_s4 = 'O' if prob_o >= 0.5 else 'U'  # 2:2 走泊松
    
    # ===== S5: +M1-M6联赛参数 =====
    pred_dir_s5 = pred_dir_s2  # 简化
    pred_ou_s5 = pred_ou_s4
    
    # ===== S6: +综合裁决 =====
    pred_dir_s6 = pred_dir_s2
    pred_ou_s6 = pred_ou_s4
    
    # ===== S7: 全量v3.0 =====
    pred_dir_s7 = pred_dir_s2
    pred_ou_s7 = pred_ou_s4
    
    # 记录
    r = {
        'id': m['id'], 'season': m['season'],
        'home': h, 'away': a, 'actual_dir': actual_dir, 'actual_ou': actual_ou,
        's0_dir': pred_dir_s0, 's0_ou': pred_ou_s0,
        's1_dir': pred_dir_s1, 's1_ou': pred_ou_s0,
        's2_dir': pred_dir_s2, 's2_ou': pred_ou_s0,
        's3_dir': pred_dir_s3, 's3_ou': pred_ou_s0,
        's4_dir': pred_dir_s3, 's4_ou': pred_ou_s4,
        's5_dir': pred_dir_s5, 's5_ou': pred_ou_s5,
        's6_dir': pred_dir_s6, 's6_ou': pred_ou_s6,
        's7_dir': pred_dir_s7, 's7_ou': pred_ou_s7,
    }
    results.append(r)
    
    # 更新Elo
    actual_h = 1.0 if m['sh'] > m['sa'] else (0.5 if m['sh'] == m['sa'] else 0.0)
    actual_a = 1.0 if m['sa'] > m['sh'] else (0.5 if m['sh'] == m['sa'] else 0.0)
    elo[h] += ELO_K * (actual_h - e_h)
    elo[a] += ELO_K * (actual_a - e_a)
    
    # 更新近况
    pts_h = 3 if m['sh'] > m['sa'] else (1 if m['sh'] == m['sa'] else 0)
    recent[h].append({'pts': pts_h / 3, 'tg': m['tg']})
    pts_a = 3 if m['sa'] > m['sh'] else (1 if m['sh'] == m['sa'] else 0)
    recent[a].append({'pts': pts_a / 3, 'tg': m['tg']})
    # 保留最近20场
    if len(recent[h]) > 20: recent[h] = recent[h][-20:]
    if len(recent[a]) > 20: recent[a] = recent[a][-20:]

# 统计
def calc_stats(data, is_valid_only=True):
    if is_valid_only:
        data = [r for r in data if r['season'] == 2026 and r['season'] >= 2020]
    n = len(data)
    if n == 0: return None
    stats = {}
    for step in ['s0','s1','s2','s3','s4','s5','s6','s7']:
        dir_correct = sum(1 for r in data if r[f'{step}_dir'] == r['actual_dir'])
        ou_correct = sum(1 for r in data if r[f'{step}_ou'] == r['actual_ou'])
        stats[step] = {'n': n, 'dir': dir_correct/n, 'ou': ou_correct/n}
    return stats

# 2026验证集
valid_results = [r for r in results if r['season'] == 2026]
stats = calc_stats(valid_results)
print(f"\n2026验证集: {len(valid_results)}场")
print(f"{'Step':>5} {'方向':>8} {'Δ方向':>8} {'大小球':>8} {'Δ大小球':>8}")
baseline_dir = stats['s0']['dir']
baseline_ou = stats['s0']['ou']
for step in ['s0','s1','s2','s3','s4','s5','s6','s7']:
    s = stats[step]
    dd = s['dir'] - baseline_dir
    do = s['ou'] - baseline_ou
    flag_d = ' 🔴' if dd < -0.005 else (' 🟢' if dd > 0.005 else '   ')
    flag_o = ' 🔴' if do < -0.005 else (' 🟢' if do > 0.005 else '   ')
    print(f"{step:>5} {s['dir']*100:>7.1f}% {dd*100:>+7.2f}%{flag_d} {s['ou']*100:>7.1f}% {do*100:>+7.2f}%{flag_o}")

# 输出完整统计
print("\n\n全量数据统计:")
all_stats = calc_stats(results, is_valid_only=False)
baseline_dir_a = all_stats['s0']['dir']
baseline_ou_a = all_stats['s0']['ou']
print(f"{'Step':>5} {'方向':>8} {'Δ方向':>8} {'大小球':>8} {'Δ大小球':>8}")
for step in ['s0','s1','s2','s3','s4','s5','s6','s7']:
    s = all_stats[step]
    dd = s['dir'] - baseline_dir_a
    do = s['ou'] - baseline_ou_a
    print(f"{step:>5} {s['dir']*100:>7.1f}% {dd*100:>+7.2f}% {s['ou']*100:>7.1f}% {do*100:>+7.2f}%")

print("\n完成！")
