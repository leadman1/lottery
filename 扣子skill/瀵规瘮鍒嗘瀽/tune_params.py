#!/usr/bin/env python3
"""K联赛v3.0调参优化 - 批量参数扫描"""
import sqlite3, math, json
from collections import defaultdict

DB = "/app/data/所有对话/主对话/K联赛预测/data/kleague.db"
conn = sqlite3.connect(DB)
cur = conn.cursor()

cur.execute("""SELECT match_id, season, home_team, away_team,
  score_home, score_away, odd_home, odd_draw, odd_away,
  p_over_25, p_under_25 FROM matches WHERE score_home IS NOT NULL
  AND score_away IS NOT NULL AND odd_home IS NOT NULL
  AND odd_draw IS NOT NULL AND odd_away IS NOT NULL
  ORDER BY season, match_id""")
all_matches = []
for row in cur.fetchall():
    all_matches.append({
        'id': row[0], 'season': row[1], 'home': row[2], 'away': row[3],
        'sh': row[4], 'sa': row[5], 'tg': row[4] + row[5],
        'oh': row[6], 'od': row[7], 'oa': row[8],
        'p_o25': row[9], 'p_u25': row[10]
    })
print(f"总场次: {len(all_matches)}")
valid = [m for m in all_matches if m['season'] == 2026]
print(f"2026验证集: {len(valid)}场")
conn.close()
print("数据加载完成")

# ===== 基础函数 =====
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

# ===== 单次回测函数 =====
def run_backtest(matches, momentum_factor=20, dei_base=3, dei_elo_thresh=50,
                 dei_elo_bonus=3, dei_lambda_thresh=2.3, dei_lambda_bonus=3,
                 cold_odds_thresh=4.0, g2_weights=None, g2_vote_thresh=3):
    """执行一次完整回测，返回各Step的准确率"""
    if g2_weights is None:
        g2_weights = [0.25, 0.25, 0.25, 0.25]
    
    elo = defaultdict(lambda: INIT_ELO)
    recent = defaultdict(list)
    results = []
    
    for m in matches:
        h, a = m['home'], m['away']
        actual_dir = get_actual_dir(m)
        actual_ou = get_actual_ou(m)
        
        # 通用计算
        e_h = elo_exp(elo[h] + ELO_BIAS, elo[a])
        e_a = 1 - e_h
        margin = 1/m['oh'] + 1/m['od'] + 1/m['oa'] - 1
        pm_h = (1/m['oh']) / (1 + margin)
        pm_d = (1/m['od']) / (1 + margin)
        pm_a = (1/m['oa']) / (1 + margin)
        
        l_h = AVG_GOALS * 0.55
        l_a = AVG_GOALS * 0.45
        l_total = l_h + l_a
        prob_o = 1 - poisson_cdf(l_total, 2)
        
        has_ou = m['p_o25'] is not None and m['p_u25'] is not None
        if has_ou:
            m_margin_ou = 1/m['p_o25'] + 1/m['p_u25'] - 1
            pm_o = (1/m['p_o25']) / (1 + m_margin_ou)
            vr_ou = pm_o / prob_o if prob_o > 0 else 99
        else:
            pm_o = prob_o
            vr_ou = 1.0
        
        # S0: 基线
        p_draw_base = 0.3
        p_h = e_h * (1 - p_draw_base)
        p_d = p_draw_base
        p_a = e_a * (1 - p_draw_base)
        vr_h = pm_h / p_h if p_h > 0 else 99
        vr_d = pm_d / p_d if p_d > 0 else 99
        vr_a = pm_a / p_a if p_a > 0 else 99
        
        vrs = [(vr_h, 'H'), (vr_d, 'D'), (vr_a, 'A')]
        vrs_ok = [(v, d) for v, d in vrs if v >= 1.08]
        if vrs_ok:
            pred_dir_s0 = max(vrs_ok, key=lambda x: x[0])[1]
        else:
            pred_dir_s0 = max([(p_h, 'H'), (p_d, 'D'), (p_a, 'A')], key=lambda x: x[0])[1]
        
        if has_ou and vr_ou > 1.15:
            pred_ou_s0 = 'U' if prob_o >= 0.5 else 'O'
        else:
            pred_ou_s0 = 'O' if prob_o >= 0.5 else 'U'
        
        # S1: 动量因子
        h_recent = recent.get(h, [])
        a_recent = recent.get(a, [])
        h_momentum = sum(r['pts'] for r in h_recent[-6:]) / max(len(h_recent[-6:]), 1)
        a_momentum = sum(r['pts'] for r in a_recent[-6:]) / max(len(a_recent[-6:]), 1)
        elo_h_s1 = elo[h] + (h_momentum - 1.0) * momentum_factor
        elo_a_s1 = elo[a] + (a_momentum - 1.0) * momentum_factor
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
        
        # S2: DEI平局制衡
        elo_diff = abs(elo[h] - elo[a])
        dei_total = dei_base
        if elo_diff < dei_elo_thresh:
            dei_total += dei_elo_bonus
        if l_total < dei_lambda_thresh:
            dei_total += dei_lambda_bonus
        p_d_s2 = min(p_draw_base + dei_total / 100, 0.45)
        p_h_s2 = e_h_s1 * (1 - p_d_s2)
        p_a_s2 = e_a_s1 * (1 - p_d_s2)
        vr_d_s2 = pm_d / p_d_s2 if p_d_s2 > 0 else 99
        vrs_s2 = [(vr_h_s1, 'H'), (vr_d_s2, 'D'), (vr_a_s1, 'A')]
        vrs_ok_s2 = [(v, d) for v, d in vrs_s2 if v >= 1.08]
        if vrs_ok_s2:
            pred_dir_s2 = max(vrs_ok_s2, key=lambda x: x[0])[1]
        else:
            pred_dir_s2 = max([(p_h_s2, 'H'), (p_d_s2, 'D'), (p_a_s2, 'A')], key=lambda x: x[0])[1]
        
        # S3: 冷门检测
        # 使用赔率+Elo差检测冷门机会
        cold_hit = False
        odd_away_for_home = m['oa']  # 客胜赔率
        elo_gap = elo[h] - elo[a]
        # 条件：主队Elo明显占优但客胜赔率低（市场看冷门），或客队Elo占优但主胜赔率低
        if elo_gap > 50 and odd_away_for_home < cold_odds_thresh:
            cold_hit = True  # 主队强但客胜赔率低=冷门信号
        elif elo_gap < -50 and m['oh'] < cold_odds_thresh:
            cold_hit = True  # 客队强但主胜赔率低=冷门信号
        
        if cold_hit:
            # 反转方向
            if pred_dir_s2 == 'H':
                pred_dir_s3 = 'A'
            elif pred_dir_s2 == 'A':
                pred_dir_s3 = 'H'
            else:
                pred_dir_s3 = pred_dir_s2
        else:
            pred_dir_s3 = pred_dir_s2
        
        # S4: G2四模型投票(大小球)
        m1_o = prob_o  # 泊松
        m2_o = 0.576   # 赛季基线
        h_ou_rate = sum(1 for r in h_recent[-6:] if r['tg'] >= 3) / max(len(h_recent[-6:]), 1)
        a_ou_rate = sum(1 for r in a_recent[-6:] if r['tg'] >= 3) / max(len(a_recent[-6:]), 1)
        m3_o = (h_ou_rate + a_ou_rate) / 2  # 近况
        m4_o = 0.5     # 交锋(默认)
        
        # 加权投票
        weighted_o = (m1_o * g2_weights[0] + m2_o * g2_weights[1] + 
                     m3_o * g2_weights[2] + m4_o * g2_weights[3])
        # 等权投票数
        o_votes = sum(1 for m in [m1_o, m2_o, m3_o, m4_o] if m >= 0.5)
        
        if o_votes >= g2_vote_thresh:
            pred_ou_s4 = 'O'
        elif o_votes <= (4 - g2_vote_thresh):
            pred_ou_s4 = 'U'
        else:
            pred_ou_s4 = 'O' if weighted_o >= 0.5 else 'U'
        
        # S5-S7 (简化: 继承S3方向 + S4大小球)
        pred_dir_s5 = pred_dir_s3
        pred_ou_s5 = pred_ou_s4
        pred_dir_s6 = pred_dir_s3
        pred_ou_s6 = pred_ou_s4
        pred_dir_s7 = pred_dir_s3
        pred_ou_s7 = pred_ou_s4
        
        results.append({
            'season': m['season'],
            's0_dir': pred_dir_s0, 's0_ou': pred_ou_s0,
            's1_dir': pred_dir_s1, 's1_ou': pred_ou_s0,
            's2_dir': pred_dir_s2, 's2_ou': pred_ou_s0,
            's3_dir': pred_dir_s3, 's3_ou': pred_ou_s0,
            's4_dir': pred_dir_s3, 's4_ou': pred_ou_s4,
            's5_dir': pred_dir_s5, 's5_ou': pred_ou_s5,
            's6_dir': pred_dir_s6, 's6_ou': pred_ou_s6,
            's7_dir': pred_dir_s7, 's7_ou': pred_ou_s7,
            'actual_dir': actual_dir, 'actual_ou': actual_ou,
        })
        
        # 更新Elo
        actual_h = 1.0 if m['sh'] > m['sa'] else (0.5 if m['sh'] == m['sa'] else 0.0)
        actual_a = 1.0 if m['sa'] > m['sh'] else (0.5 if m['sh'] == m['sa'] else 0.0)
        elo[h] += ELO_K * (actual_h - e_h)
        elo[a] += ELO_K * (actual_a - e_a)
        pts_h = 3 if m['sh'] > m['sa'] else (1 if m['sh'] == m['sa'] else 0)
        recent[h].append({'pts': pts_h / 3, 'tg': m['tg']})
        pts_a = 3 if m['sa'] > m['sh'] else (1 if m['sh'] == m['sa'] else 0)
        recent[a].append({'pts': pts_a / 3, 'tg': m['tg']})
        if len(recent[h]) > 20: recent[h] = recent[h][-20:]
        if len(recent[a]) > 20: recent[a] = recent[a][-20:]
    
    # 统计2026验证集
    valid = [r for r in results if r['season'] == 2026]
    n = len(valid)
    if n == 0: return None
    stats = {}
    for step in ['s0','s1','s2','s3','s4','s5','s6','s7']:
        dc = sum(1 for r in valid if r[f'{step}_dir'] == r['actual_dir'])
        oc = sum(1 for r in valid if r[f'{step}_ou'] == r['actual_ou'])
        stats[step] = {'n': n, 'dir_pct': dc/n, 'ou_pct': oc/n}
    return stats

# ===== 调参扫描 =====
print("\n" + "="*70)
print("K联赛v3.0 调参优化扫描（2026验证集）")
print("="*70)

# ===== 1. S1-动量因子校准 =====
print("\n" + "-"*50)
print("【S1】动量修正系数校准")
print("-"*50)
baseline = run_backtest(all_matches, momentum_factor=0)
print(f"{'系数':>6} {'方向':>8} {'大小球':>8} {'Δ方向':>8} {'Δ大小球':>8}")
bd = baseline['s1']['dir_pct']
bo = baseline['s1']['ou_pct']
print(f"{'0':>6} {bd*100:>7.1f}% {bo*100:>7.1f}% {'+0.00%':>8} {'+0.00%':>8} (基线,mf=0)")

best_mf_dir, best_mf_ou = 0, 0
best_mf_dir_pct, best_mf_ou_pct = bd, bo

for mf in [5, 10, 15, 20, 25]:
    s = run_backtest(all_matches, momentum_factor=mf)
    dd = s['s1']['dir_pct'] - bd
    do = s['s1']['ou_pct'] - bo
    f_d = '🟢' if dd > 0.002 else ('🔴' if dd < -0.002 else '—')
    f_o = '🟢' if do > 0.002 else ('🔴' if do < -0.002 else '—')
    print(f"{mf:>6} {s['s1']['dir_pct']*100:>7.1f}% {s['s1']['ou_pct']*100:>7.1f}% {dd*100:>+7.2f}%{f_d} {do*100:>+7.2f}%{f_o}")
    if s['s1']['dir_pct'] > best_mf_dir_pct:
        best_mf_dir_pct = s['s1']['dir_pct']
        best_mf_dir = mf
    if s['s1']['ou_pct'] > best_mf_ou_pct:
        best_mf_ou_pct = s['s1']['ou_pct']
        best_mf_ou = mf

print(f"\n方向最优系数: {best_mf_dir} ({best_mf_dir_pct*100:.1f}%)")
print(f"大小球最优系数: {best_mf_ou} ({best_mf_ou_pct*100:.1f}%)")

# ===== 2. S2-DEI修正幅度校准 =====
print("\n" + "-"*50)
print("【S2】DEI平局修正幅度校准")
print("-"*50)

dei_configs = [
    ("基准(3/3/3)", 3, 50, 3, 2.3, 3),
    ("低中(5/5/5)", 5, 50, 5, 2.3, 5),
    ("中(8/5/5)", 8, 50, 5, 2.3, 5),
    ("中高(10/8/5)", 10, 50, 8, 2.3, 5),
    ("高(15/10/8)", 15, 50, 10, 2.3, 8),
]
bd_s2 = run_backtest(all_matches, momentum_factor=best_mf_dir)['s2']['dir_pct']
print(f"{'配置':>12} {'方向':>8} {'Δ方向':>8}")
for name, db, det, deb, dlt, dlb in dei_configs:
    s = run_backtest(all_matches, momentum_factor=best_mf_dir,
                     dei_base=db, dei_elo_thresh=det, dei_elo_bonus=deb,
                     dei_lambda_thresh=dlt, dei_lambda_bonus=dlb)
    dd = s['s2']['dir_pct'] - bd_s2
    f = '🟢' if dd > 0.002 else ('🔴' if dd < -0.002 else '—')
    print(f"{name:>12} {s['s2']['dir_pct']*100:>7.1f}% {dd*100:>+7.2f}%{f}")

# 找到最佳DEI配置
best_dei = dei_configs[0]
best_dei_pct = bd_s2
for cfg in dei_configs:
    s = run_backtest(all_matches, momentum_factor=best_mf_dir,
                     dei_base=cfg[1], dei_elo_thresh=cfg[2], dei_elo_bonus=cfg[3],
                     dei_lambda_thresh=cfg[4], dei_lambda_bonus=cfg[5])
    if s['s2']['dir_pct'] > best_dei_pct:
        best_dei_pct = s['s2']['dir_pct']
        best_dei = cfg
print(f"\n最优DEI配置: {best_dei[0]} ({best_dei_pct*100:.1f}%)")

# ===== 3. S3-冷门阈值校准 =====
print("\n" + "-"*50)
print("【S3】冷门检测阈值校准")
print("-"*50)
bd_s3 = run_backtest(all_matches, momentum_factor=best_mf_dir,
                     dei_base=best_dei[1], dei_elo_thresh=best_dei[2],
                     dei_elo_bonus=best_dei[3], dei_lambda_thresh=best_dei[4],
                     dei_lambda_bonus=best_dei[5])['s3']['dir_pct']
print(f"{'阈值':>6} {'方向':>8} {'Δ方向':>8}")
for ct in [2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0]:
    s = run_backtest(all_matches, momentum_factor=best_mf_dir,
                     dei_base=best_dei[1], dei_elo_thresh=best_dei[2],
                     dei_elo_bonus=best_dei[3], dei_lambda_thresh=best_dei[4],
                     dei_lambda_bonus=best_dei[5], cold_odds_thresh=ct)
    dd = s['s3']['dir_pct'] - bd_s3
    f = '🟢' if dd > 0.002 else ('🔴' if dd < -0.002 else '—')
    print(f"{ct:>6.1f} {s['s3']['dir_pct']*100:>7.1f}% {dd*100:>+7.2f}%{f}")

# ===== 4. S4-G2权重校准 =====
print("\n" + "-"*50)
print("【S4】G2四模型权重校准（大小球）")
print("-"*50)

# 找到最优冷门阈值
bd_s4 = run_backtest(all_matches, momentum_factor=best_mf_dir,
                     dei_base=best_dei[1], dei_elo_thresh=best_dei[2],
                     dei_elo_bonus=best_dei[3], dei_lambda_thresh=best_dei[4],
                     dei_lambda_bonus=best_dei[5])['s4']['ou_pct']

# 先测最优冷门阈值
best_ct = 4.0
best_ct_pct = bd_s4
for ct in [2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0]:
    s = run_backtest(all_matches, momentum_factor=best_mf_dir,
                     dei_base=best_dei[1], dei_elo_thresh=best_dei[2],
                     dei_elo_bonus=best_dei[3], dei_lambda_thresh=best_dei[4],
                     dei_lambda_bonus=best_dei[5], cold_odds_thresh=ct)
    if s['s4']['dir_pct'] > best_ct_pct:
        best_ct_pct = s['s4']['dir_pct']
        best_ct = ct

print(f"最优冷门阈值: {best_ct} (方向{best_ct_pct*100:.1f}%)")

weight_configs = [
    ("等权(25/25/25/25)", [0.25, 0.25, 0.25, 0.25], 3),
    ("泊松+10(35/20/20/25)", [0.35, 0.20, 0.20, 0.25], 3),
    ("泊松+15(40/20/20/20)", [0.40, 0.20, 0.20, 0.20], 3),
    ("泊松主导(50/15/15/20)", [0.50, 0.15, 0.15, 0.20], 3),
    ("近况+5(25/20/30/25)", [0.25, 0.20, 0.30, 0.25], 3),
    ("赛季基线+10(20/35/20/25)", [0.20, 0.35, 0.20, 0.25], 3),
    ("硬阈值3票(25/25/25/25)", [0.25, 0.25, 0.25, 0.25], 3),
    ("硬阈值2票(25/25/25/25)", [0.25, 0.25, 0.25, 0.25], 2),
    ("硬阈值4票(25/25/25/25)", [0.25, 0.25, 0.25, 0.25], 4),
]

print(f"{'配置':>22} {'大小球':>8} {'Δ大小球':>8}")
for name, w, vt in weight_configs:
    s = run_backtest(all_matches, momentum_factor=best_mf_dir,
                     dei_base=best_dei[1], dei_elo_thresh=best_dei[2],
                     dei_elo_bonus=best_dei[3], dei_lambda_thresh=best_dei[4],
                     dei_lambda_bonus=best_dei[5], cold_odds_thresh=best_ct,
                     g2_weights=w, g2_vote_thresh=vt)
    do = s['s4']['ou_pct'] - bd_s4
    f = '🟢' if do > 0.002 else ('🔴' if do < -0.002 else '—')
    print(f"{name:>22} {s['s4']['ou_pct']*100:>7.1f}% {do*100:>+7.2f}%{f}")

# ===== 5. 最终最优组合 =====
print("\n" + "="*70)
print("【最终】最优参数组合 vs 基线对比")
print("="*70)

# 基线(原参数)
base_s = run_backtest(all_matches, momentum_factor=20, dei_base=3, dei_elo_thresh=50,
                      dei_elo_bonus=3, dei_lambda_thresh=2.3, dei_lambda_bonus=3,
                      cold_odds_thresh=4.0, g2_weights=[0.25,0.25,0.25,0.25], g2_vote_thresh=3)

# 最优方向配置
opt_dir_s = run_backtest(all_matches, momentum_factor=best_mf_dir,
                         dei_base=best_dei[1], dei_elo_thresh=best_dei[2],
                         dei_elo_bonus=best_dei[3], dei_lambda_thresh=best_dei[4],
                         dei_lambda_bonus=best_dei[5], cold_odds_thresh=best_ct,
                         g2_weights=[0.25,0.25,0.25,0.25], g2_vote_thresh=3)

# 最优大小球配置: 找G2最优
best_ou_name, best_ou_w, best_ou_vt = weight_configs[0]
best_ou_pct = bd_s4
for name, w, vt in weight_configs:
    s = run_backtest(all_matches, momentum_factor=best_mf_dir,
                     dei_base=best_dei[1], dei_elo_thresh=best_dei[2],
                     dei_elo_bonus=best_dei[3], dei_lambda_thresh=best_dei[4],
                     dei_lambda_bonus=best_dei[5], cold_odds_thresh=best_ct,
                     g2_weights=w, g2_vote_thresh=vt)
    if s['s4']['ou_pct'] > best_ou_pct:
        best_ou_pct = s['s4']['ou_pct']
        best_ou_name, best_ou_w, best_ou_vt = name, w, vt

opt_ou_s = run_backtest(all_matches, momentum_factor=best_mf_dir,
                        dei_base=best_dei[1], dei_elo_thresh=best_dei[2],
                        dei_elo_bonus=best_dei[3], dei_lambda_thresh=best_dei[4],
                        dei_lambda_bonus=best_dei[5], cold_odds_thresh=best_ct,
                        g2_weights=best_ou_w, g2_vote_thresh=best_ou_vt)

print(f"\n{'指标':>8} {'基线(S0)':>10} {'基线(S7)':>10} {'最优方向':>10} {'最优大小球':>10}")
print(f"{'方向':>8} {base_s['s0']['dir_pct']*100:>9.1f}% {base_s['s7']['dir_pct']*100:>9.1f}% {opt_dir_s['s7']['dir_pct']*100:>9.1f}% {opt_ou_s['s7']['dir_pct']*100:>9.1f}%")
print(f"{'大小球':>8} {base_s['s0']['ou_pct']*100:>9.1f}% {base_s['s7']['ou_pct']*100:>9.1f}% {opt_dir_s['s7']['ou_pct']*100:>9.1f}% {opt_ou_s['s7']['ou_pct']*100:>9.1f}%")

print(f"\n最优方向参数: 动量系数={best_mf_dir}, DEI={best_dei[0]}, 冷门阈值={best_ct}")
print(f"最优大小球参数: G2={best_ou_name}")

# ===== 全Step对比(最优方向) =====
print("\n最优方向参数全Step对比:")
print(f"{'Step':>5} {'方向':>8} {'Δ基线':>8} {'大小球':>8} {'Δ基线':>8}")
for step in ['s0','s1','s2','s3','s4']:
    b = base_s[step]
    o = opt_dir_s[step]
    dd = o['dir_pct'] - b['dir_pct']
    do = o['ou_pct'] - b['ou_pct']
    fd = '🟢' if dd > 0.002 else ('🔴' if dd < -0.002 else '—')
    fo = '🟢' if do > 0.002 else ('🔴' if do < -0.002 else '—')
    print(f"{step:>5} {o['dir_pct']*100:>7.1f}% {dd*100:>+7.2f}%{fd} {o['ou_pct']*100:>7.1f}% {do*100:>+7.2f}%{fo}")

print("\n调参完成！")
