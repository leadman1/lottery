# K联赛让球回测脚本 v1.0 - MLS v2三重阈值移植
# 从sportalic.com获取第1-17轮共102场比赛数据
import math, csv

lg_avg = 2.27
bias = -80
k_sens = 0.006
rho = 0.05
lmbda_max_h = 2.0
lmbda_max_a = 1.8

# ===== 12队Elo =====
elo = {
    "全北现代": 1637.2, "FC首尔": 1568.4, "蔚山HD": 1558.1,
    "仁川联队": 1546.2, "江原FC": 1539.7, "金泉尚武": 1528.5,
    "济州SK": 1521.8, "浦项制铁": 1508.6, "富川FC": 1502.3,
    "大田市民": 1493.7, "FC安养": 1487.4, "光州FC": 1436.3
}

# ===== 12队场均进/失 (home_gf, home_ga, away_gf, away_ga) =====
stats = {
    "全北现代": (1.73, 0.53, 1.07, 1.07),
    "FC首尔": (1.87, 0.67, 1.73, 0.93),
    "蔚山HD": (1.13, 1.38, 1.80, 1.29),
    "仁川联队": (1.60, 1.27, 1.20, 1.00),
    "江原FC": (1.20, 0.73, 1.33, 0.60),
    "金泉尚武": (1.13, 1.27, 0.87, 1.53),
    "济州SK": (0.93, 1.33, 0.80, 0.80),
    "浦项制铁": (0.60, 0.93, 1.00, 0.67),
    "富川FC": (0.67, 1.13, 0.80, 0.87),
    "大田市民": (0.73, 1.13, 1.53, 1.00),
    "FC安养": (1.13, 1.20, 1.40, 0.93),
    "光州FC": (0.53, 2.07, 0.40, 2.87)
}

# ===== HFA系数 =====
hfa = {
    "全北现代": 0.53, "FC首尔": 0.02, "蔚山HD": -0.05,
    "仁川联队": 0.05, "江原FC": 0.12, "金泉尚武": 0.15,
    "济州SK": -0.20, "浦项制铁": -0.38, "富川FC": 0.10,
    "大田市民": -0.66, "FC安养": 0.08, "光州FC": 0.51
}

# ===== 核心函数 =====
def elo_p(he, ae):
    d = he - ae
    ph = 1/(1+math.exp(-k_sens*(d+bias)))
    pd = max(0.15, min(0.40, 0.28*(1-0.3*abs(d)/200)))
    pa = 1-ph-pd
    s = ph+pd+pa
    return ph/s, pd/s, pa/s

def compute_l(h_team, a_team):
    s_h = stats[h_team]
    s_a = stats[a_team]
    lh = (s_h[0]/(lg_avg/2)) * (s_a[3]/(lg_avg/2)) * (lg_avg/2)
    la = (s_a[2]/(lg_avg/2)) * (s_h[1]/(lg_avg/2)) * (lg_avg/2)
    hf = hfa.get(h_team, 0)
    if hf > 0: lh *= (1 + hf*0.3)
    elif hf < 0: lh *= (1 + hf*0.3)
    return min(lh, lmbda_max_h), min(la, lmbda_max_a)

def pp(l, k):
    return math.exp(-l)*(l**k)/math.factorial(k)

def dc(i, j, l1, l2, r):
    if i==0 and j==0: return 1-l1*l2*r
    if i==0 and j==1: return 1+l1*r
    if i==1 and j==0: return 1+l2*r
    if i==1 and j==1: return 1-r
    return 1

def poisson_matrix(lh, la, r):
    probs = {}
    for i in range(8):
        for j in range(8):
            probs[(i,j)] = pp(lh,i)*pp(la,j)*dc(i,j,lh,la,r)
    s = sum(probs.values())
    return {k: v/s for k, v in probs.items()}

def net_goal_dist(probs):
    ng = {}
    for (i,j), v in probs.items():
        nd = i - j
        ng[nd] = ng.get(nd, 0) + v
    return ng

def ah_probs(probs, N):
    # N > 0: home team gives N goals (主队让N球)
    # N < 0: away team gives |N| goals (客队让|N|球/主队受让)
    pw = sum(v for (i,j), v in probs.items() if i-j > N)
    pd = sum(v for (i,j), v in probs.items() if i-j == N)
    pl = sum(v for (i,j), v in probs.items() if i-j < N)
    return pw, pd, pl

def fair_probs(odds):
    inv = [1/x for x in odds]
    s = sum(inv)
    return [x/s for x in inv], s-1
