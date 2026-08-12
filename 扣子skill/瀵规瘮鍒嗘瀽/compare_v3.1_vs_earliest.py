#!/usr/bin/env python3
"""对比v3.1 vs 最早框架（v2.x）在2026赛季的命中率"""
import sqlite3, math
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
conn.close()

print(f"总场次: {len(all_matches)}")
valid_2026 = [m for m in all_matches if m['season'] == 2026]
print(f"2026赛季: {len(valid_2026)}场")
print(f"  2026赛季共{len(valid_2026)}场")

# ===== 基础函数 =====
ELO_K, ELO_BIAS, INIT_ELO = 32, 60, 1500
AVG_GOALS = 2.99
RHO = 0.05

def poisson_cdf(l, k):
    return sum(math.exp(-l) * (l ** i) / math.factorial(i) for i in range(k + 1))

def elo_exp(r_a, r_b):
    return 1.0 / (1 + 10 ** ((r_b - r_a) / 400.0))

def get_actual_dir(m):
    if m['sh'] > m['sa']: return 'H'
    elif m['sh'] == m['sa']: return 'D'
    else: return 'A'

def get_actual_ou(m):
    return 'O' if m['tg'] >= 3 else 'U'

# ===== v3.1 完整参数 =====
# S0基线 → 动量关闭(0) → DEI(3/3/3) → 冷门(2.0) → G2 4票硬阈值
def run_v3_1(matches):
    elo = defaultdict(lambda: INIT_ELO)
    recent = defaultdict(list)
    dir_correct, ou_correct = 0, 0
    total = len(matches)
    
    for m in matches:
        h, a = m['home'], m['away']
        actual_dir = get_actual_dir(m)
        actual_ou = get_actual_ou(m)
        
        # 通用计算（同调参脚本）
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
        
        # 有大小球赔率
        has_ou = m['p_o25'] is not None and m['p_u25'] is not None
        if has_ou:
            m_margin_ou = 1/m['p_o25'] + 1/m['p_u25'] - 1
            pm_o = (1/m['p_o25']) / (1 + m_margin_ou)
            vr_ou = pm_o / prob_o if prob_o > 0 else 99
        else:
            vr_ou = 1.0
        
        # ===== v3.1 方向决策 =====
        # S0: 基础Elo概率
        p_draw_base = 0.3
        p_h = e_h * (1 - p_draw_base)
        p_d = p_draw_base
        p_a = e_a * (1 - p_draw_base)
        
        # v3.1: 动量关闭(=S0方向不做修正)
        # D6 DEI修正(基准3/3/3)
        elo_diff = abs(elo[h] - elo[a])
        dei_bonus = 3  # 联赛平局溢价
        if elo_diff < 50: dei_bonus += 3
        if l_total < 2.3: dei_bonus += 3
        p_d_dei = min(p_draw_base + dei_bonus / 100, 0.45)
        p_h_dei = e_h * (1 - p_d_dei)
        p_a_dei = e_a * (1 - p_d_dei)
        
        # VR决策
        vr_dei_h = pm_h / p_h_dei if p_h_dei > 0 else 99
        vr_dei_d = pm_d / p_d_dei if p_d_dei > 0 else 99
        vr_dei_a = pm_a / p_a_dei if p_a_dei > 0 else 99
        
        vrs_dei = [(vr_dei_h, 'H'), (vr_dei_d, 'D'), (vr_dei_a, 'A')]
        vrs_ok_dei = [(v, d) for v, d in vrs_dei if v >= 1.08]
        if vrs_ok_dei:
            pred_dir = max(vrs_ok_dei, key=lambda x: x[0])[1]
        else:
            pred_dir = max([(p_h_dei, 'H'), (p_d_dei, 'D'), (p_a_dei, 'A')], key=lambda x: x[0])[1]
        
        # 冷门阈值2.0：极端冷门赔率时反转
        # 冷门评分简化版：赔率最低方如果VR极高(>2.0)，说明市场过热，反转
        vrs_sorted = sorted(vrs_dei, key=lambda x: x[0], reverse=True)
        top_vr, top_dir = vrs_sorted[0]
        if top_vr >= 2.0 and top_vr >= vrs_sorted[1][0] * 1.5:
            # 极端冷门触发热门反转
            if top_dir == 'H':
                # 主胜过热→转平或客
                if vr_dei_a >= 1.08: pred_dir = 'A'
                elif vr_dei_d >= 1.08: pred_dir = 'D'
            elif top_dir == 'A':
                if vr_dei_h >= 1.08: pred_dir = 'H'
                elif vr_dei_d >= 1.08: pred_dir = 'D'
            elif top_dir == 'D':
                if vr_dei_h >= 1.08 and vr_dei_h > vr_dei_a: pred_dir = 'H'
                elif vr_dei_a >= 1.08: pred_dir = 'A'
        
        # ===== v3.1 大小球决策（G2 4票硬阈值） =====
        # 4个模型
        m1_o = prob_o  # 泊松
        
        # 赛季基线
        season_over_rate = sum(1 for r in recent.get(h, []) + recent.get(a, []) if r.get('tg', 0) >= 3) / max(len(recent.get(h, [])) + len(recent.get(a, [])), 1)
        m2_o = season_over_rate if season_over_rate > 0 else 0.576
        
        # 近况
        h_ou = sum(1 for r in recent.get(h, [])[-6:] if r['tg'] >= 3) / max(len(recent.get(h, [])[-6:]), 1)
        a_ou = sum(1 for r in recent.get(a, [])[-6:] if r['tg'] >= 3) / max(len(recent.get(a, [])[-6:]), 1)
        m3_o = (h_ou + a_ou) / 2 if (h_ou + a_ou) > 0 else 0.5
        
        m4_o = 0.5  # 简化交锋
        
        o_votes = sum(1 for mp in [m1_o, m2_o, m3_o, m4_o] if mp >= 0.5)
        
        # G2 4票硬阈值：4票全票通过才改方向
        if o_votes == 4:
            pred_ou = 'O'
        elif o_votes == 0:
            pred_ou = 'U'
        else:
            # 分歧→VR_ou fallback
            if has_ou and vr_ou > 1.15:
                pred_ou = 'U' if prob_o >= 0.5 else 'O'
            else:
                pred_ou = 'O' if prob_o >= 0.5 else 'U'
        
        # 统计
        if pred_dir == actual_dir: dir_correct += 1
        if pred_ou == actual_ou: ou_correct += 1
        
        # 更新Elo
        actual_h = 1.0 if m['sh'] > m['sa'] else (0.5 if m['sh'] == m['sa'] else 0.0)
        actual_a = 1.0 if m['sa'] > m['sh'] else (0.5 if m['sh'] == m['sa'] else 0.0)
        elo[h] += ELO_K * (actual_h - e_h)
        elo[a] += ELO_K * (actual_a - e_a)
        
        recent[h].append({'pts': (3 if m['sh'] > m['sa'] else 1 if m['sh'] == m['sa'] else 0) / 3, 'tg': m['tg']})
        recent[a].append({'pts': (3 if m['sa'] > m['sh'] else 1 if m['sh'] == m['sa'] else 0) / 3, 'tg': m['tg']})
        if len(recent[h]) > 20: recent[h] = recent[h][-20:]
        if len(recent[a]) > 20: recent[a] = recent[a][-20:]
    
    return dir_correct/total*100, ou_correct/total*100, total

# ===== 运行v3.1 =====
# 2026赛季
dir_2026, ou_2026, n_2026 = run_v3_1(valid_2026)
# 全量历史
dir_all, ou_all, n_all = run_v3_1(all_matches)

print(f"\n========== v3.1 参数回测结果 ==========")
print(f"{'数据集':>12} {'场次':>6} {'方向':>8} {'大小球':>8}")
print(f"{'2026赛季':>12} {n_2026:>6} {dir_2026:>7.1f}% {ou_2026:>7.1f}%")
print(f"{'全量3552场':>12} {n_all:>6} {dir_all:>7.1f}% {ou_all:>7.1f}%")

# 对比：调参文件已有数据
print(f"\n========== 调参文件已有数据 ==========")
print(f"原v3.0(85场): 方向43.5%  大小球38.8%")
print(f"v3.1调优(85场): 方向48.2%  大小球49.4%  (来自调参文件)")
print(f"基线S0(85场): 方向47.1%  大小球40.0%  (纯Elo+泊松)")
print(f"\n========== 最早框架数据(来自历史记录) ==========")
print(f"v2.17.0全赛季: 方向36.6%  大小球51.8%")
print(f"  K1方向41.7%  K2方向32.8%")
print(f"  K1大小球44.8%  K2大小球57.0%")
