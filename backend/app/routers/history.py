"""历史数据规律分析路由 - 独立数据库，支持多联赛"""
import sqlite3
import os
import glob
from typing import Optional, List
from fastapi import APIRouter, Query
from app.routers.team_names import translate_matches, get_team_name_cn, get_team_name_en

router = APIRouter(prefix="/history", tags=["历史规律分析"])

# 历史数据库根目录
HISTORY_DB_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "database"))


def scan_leagues():
    """扫描database目录下所有联赛数据库
    验证数据库有效性：必须包含matches表且含score_home/score_away字段
    """
    leagues = []
    if not os.path.isdir(HISTORY_DB_DIR):
        return leagues
    for folder in os.listdir(HISTORY_DB_DIR):
        folder_path = os.path.join(HISTORY_DB_DIR, folder)
        if not os.path.isdir(folder_path):
            continue
        # 查找该文件夹下的.db文件
        db_files = glob.glob(os.path.join(folder_path, "*.db"))
        for db_file in db_files:
            # 验证数据库结构，跳过不兼容的库
            if _validate_db(db_file):
                leagues.append({
                    "id": folder,
                    "name": folder,
                    "db_path": db_file,
                })
                break  # 取第一个有效的.db文件
    return leagues


def _validate_db(db_path: str) -> bool:
    """验证数据库是否含历史规律模块必需的表和字段"""
    try:
        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='matches'")
        if not c.fetchone():
            conn.close()
            return False
        c.execute("PRAGMA table_info(matches)")
        cols = {row[1] for row in c.fetchall()}
        conn.close()
        required = {"score_home", "score_away", "season", "match_date", "home_team", "away_team"}
        return required.issubset(cols)
    except Exception:
        return False


def get_history_db(league_id: Optional[str] = None):
    """获取指定联赛的历史数据库连接"""
    leagues = scan_leagues()
    if not leagues:
        return None
    
    if league_id:
        for lg in leagues:
            if lg["id"] == league_id:
                db_path = lg["db_path"]
                break
        else:
            return None
    else:
        db_path = leagues[0]["db_path"]
    
    if not os.path.exists(db_path):
        return None
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def _get_id_field(conn) -> str:
    """获取主键字段名：部分旧库用match_id而非id"""
    c = conn.cursor()
    c.execute("PRAGMA table_info(matches)")
    cols = {row[1] for row in c.fetchall()}
    return "id" if "id" in cols else "match_id"


def _normalize_ht_result(val):
    """归一化半场结果：H/D/A 或 home/draw/away → H/D/A"""
    if val is None:
        return None
    v = str(val).strip().upper()
    if v in ("H", "HOME"):
        return "H"
    if v in ("D", "DRAW"):
        return "D"
    if v in ("A", "AWAY"):
        return "A"
    return None


def build_where_clause(
    seasons: Optional[str] = None,
    home_team: Optional[str] = None,
    away_team: Optional[str] = None,
    odd_home_min: Optional[float] = None,
    odd_home_max: Optional[float] = None,
    odd_draw_min: Optional[float] = None,
    odd_draw_max: Optional[float] = None,
    odd_away_min: Optional[float] = None,
    odd_away_max: Optional[float] = None,
    ah_handicap: Optional[float] = None,
):
    """构建WHERE子句"""
    conditions = ["score_home IS NOT NULL"]
    params = []

    if seasons:
        season_list = [s.strip() for s in seasons.split(",")]
        placeholders = ",".join(["?"] * len(season_list))
        conditions.append(f"season IN ({placeholders})")
        params.extend(season_list)

    if home_team:
        conditions.append("home_team LIKE ?")
        params.append(f"%{home_team}%")
    if away_team:
        conditions.append("away_team LIKE ?")
        params.append(f"%{away_team}%")
    if odd_home_min is not None:
        conditions.append("odd_home >= ?")
        params.append(odd_home_min)
    if odd_home_max is not None:
        conditions.append("odd_home <= ?")
        params.append(odd_home_max)
    if odd_draw_min is not None:
        conditions.append("odd_draw >= ?")
        params.append(odd_draw_min)
    if odd_draw_max is not None:
        conditions.append("odd_draw <= ?")
        params.append(odd_draw_max)
    if odd_away_min is not None:
        conditions.append("odd_away >= ?")
        params.append(odd_away_min)
    if odd_away_max is not None:
        conditions.append("odd_away <= ?")
        params.append(odd_away_max)
    if ah_handicap is not None:
        conditions.append("ah_handicap = ?")
        params.append(ah_handicap)

    where = " AND ".join(conditions)
    return where, params


@router.get("/leagues")
def get_leagues():
    """获取所有可用联赛（含场次和赛季信息）"""
    leagues = scan_leagues()
    result = []
    for lg in leagues:
        try:
            conn = sqlite3.connect(lg["db_path"])
            c = conn.cursor()
            total = c.execute("SELECT COUNT(*) FROM matches WHERE score_home IS NOT NULL").fetchone()[0]
            c.execute("SELECT DISTINCT season FROM matches WHERE score_home IS NOT NULL ORDER BY season DESC")
            seasons = [str(r[0]) for r in c.fetchall()]
            conn.close()
            result.append({
                "id": lg["id"],
                "name": lg["name"],
                "total_matches": total,
                "seasons": ",".join(seasons[:4]) + (f"...共{len(seasons)}个赛季" if len(seasons) > 4 else ""),
            })
        except Exception:
            result.append({"id": lg["id"], "name": lg["name"], "total_matches": 0, "seasons": ""})
    return {"leagues": result}


@router.get("/filters")
def get_filters(league: Optional[str] = Query(None, description="联赛ID")):
    """获取筛选选项（赛季、球队等）"""
    conn = get_history_db(league)
    if not conn:
        return {"error": "历史数据库不存在"}

    c = conn.cursor()
    
    # 赛季列表
    c.execute("SELECT DISTINCT season FROM matches WHERE score_home IS NOT NULL ORDER BY season DESC")
    seasons = [row[0] for row in c.fetchall()]

    # 球队列表
    c.execute("""
        SELECT DISTINCT home_team FROM matches WHERE score_home IS NOT NULL
        UNION SELECT DISTINCT away_team FROM matches WHERE score_home IS NOT NULL
        ORDER BY home_team
    """)
    teams = [row[0] for row in c.fetchall()]

    # 盘口列表
    c.execute("SELECT DISTINCT ah_handicap FROM matches WHERE ah_handicap IS NOT NULL ORDER BY ah_handicap")
    handicaps = [row[0] for row in c.fetchall()]

    # 总比赛数
    total = c.execute("SELECT COUNT(*) FROM matches WHERE score_home IS NOT NULL").fetchone()[0]

    conn.close()

    return {
        "seasons": seasons,
        "teams": teams,
        "handicaps": handicaps,
        "league": league,
        "total_matches": total,
    }


@router.get("/matches")
def get_matches(
    league: Optional[str] = Query(None, description="联赛ID"),
    seasons: Optional[str] = Query(None, description="赛季,逗号分隔"),
    home_team: Optional[str] = None,
    away_team: Optional[str] = None,
    odd_home_min: Optional[float] = None,
    odd_home_max: Optional[float] = None,
    odd_draw_min: Optional[float] = None,
    odd_draw_max: Optional[float] = None,
    odd_away_min: Optional[float] = None,
    odd_away_max: Optional[float] = None,
    ah_handicap: Optional[float] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    """筛选比赛列表（分页）"""
    conn = get_history_db(league)
    if not conn:
        return {"error": "历史数据库不存在"}

    c = conn.cursor()
    where, params = build_where_clause(
        seasons, home_team, away_team,
        odd_home_min, odd_home_max,
        odd_draw_min, odd_draw_max,
        odd_away_min, odd_away_max,
        ah_handicap,
    )

    # 总数
    total = c.execute(f"SELECT COUNT(*) FROM matches WHERE {where}", params).fetchone()[0]

    # 分页查询（兼容id/match_id字段名）
    id_field = _get_id_field(conn)
    offset = (page - 1) * page_size
    rows = c.execute(
        f"""SELECT {id_field} as id, season, match_date, home_team, away_team,
            score_home, score_away, ht_result,
            odd_home, odd_draw, odd_away,
            ah_handicap, ah_home_odds, ah_away_odds,
            p_over_25, p_under_25
            FROM matches WHERE {where} ORDER BY match_date DESC LIMIT ? OFFSET ?""",
        params + [page_size, offset]
    ).fetchall()

    matches = [dict(row) for row in rows]
    # 归一化半场结果格式为 H/D/A
    for m in matches:
        m["ht_result"] = _normalize_ht_result(m.get("ht_result"))
    # 翻译球队名称为中文
    matches = translate_matches(matches)
    conn.close()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "matches": matches,
    }


@router.get("/stats")
def get_stats(
    league: Optional[str] = Query(None, description="联赛ID"),
    seasons: Optional[str] = None,
    home_team: Optional[str] = None,
    away_team: Optional[str] = None,
    odd_home_min: Optional[float] = None,
    odd_home_max: Optional[float] = None,
    odd_draw_min: Optional[float] = None,
    odd_draw_max: Optional[float] = None,
    odd_away_min: Optional[float] = None,
    odd_away_max: Optional[float] = None,
    ah_handicap: Optional[float] = None,
):
    """规律统计（核心接口）"""
    conn = get_history_db(league)
    if not conn:
        return {"error": "历史数据库不存在"}

    c = conn.cursor()
    where, params = build_where_clause(
        seasons, home_team, away_team,
        odd_home_min, odd_home_max,
        odd_draw_min, odd_draw_max,
        odd_away_min, odd_away_max,
        ah_handicap,
    )

    rows = c.execute(
        f"""SELECT score_home, score_away, ht_result, ah_handicap, ah_home_odds, ah_away_odds, 
            p_over_25, p_under_25, odd_home, odd_draw, odd_away 
            FROM matches WHERE {where}""",
        params
    ).fetchall()

    total = len(rows)
    if total == 0:
        conn.close()
        return {"total": 0, "message": "没有符合条件的比赛"}

    # === 方向胜率 ===
    home_wins = sum(1 for r in rows if r["score_home"] > r["score_away"])
    draws = sum(1 for r in rows if r["score_home"] == r["score_away"])
    away_wins = sum(1 for r in rows if r["score_home"] < r["score_away"])

    direction_stats = {
        "home_win": {"count": home_wins, "rate": round(home_wins / total * 100, 1)},
        "draw": {"count": draws, "rate": round(draws / total * 100, 1)},
        "away_win": {"count": away_wins, "rate": round(away_wins / total * 100, 1)},
    }

    # === 亚盘规律（按盘口分组）===
    ah_stats = {}
    for r in rows:
        hc = r["ah_handicap"]
        if hc is None:
            continue
        hc_key = str(hc)
        if hc_key not in ah_stats:
            ah_stats[hc_key] = {"handicap": hc, "total": 0, "upper": 0, "lower": 0, "push": 0}

        ah_stats[hc_key]["total"] += 1
        adjusted = r["score_home"] - hc
        if adjusted > r["score_away"]:
            ah_stats[hc_key]["upper"] += 1
        elif adjusted < r["score_away"]:
            ah_stats[hc_key]["lower"] += 1
        else:
            ah_stats[hc_key]["push"] += 1

    ah_list = []
    for key, stat in sorted(ah_stats.items(), key=lambda x: x[1]["handicap"]):
        if stat["total"] > 0:
            stat["upper_rate"] = round(stat["upper"] / stat["total"] * 100, 1)
            stat["lower_rate"] = round(stat["lower"] / stat["total"] * 100, 1)
            stat["push_rate"] = round(stat["push"] / stat["total"] * 100, 1)
            ah_list.append(stat)

    # === 大小球规律 ===
    over_count = sum(1 for r in rows if (r["score_home"] + r["score_away"]) > 2.5)
    under_count = sum(1 for r in rows if (r["score_home"] + r["score_away"]) < 2.5)
    over_under_stats = {
        "over_25": {"count": over_count, "rate": round(over_count / total * 100, 1)},
        "under_25": {"count": under_count, "rate": round(under_count / total * 100, 1)},
        "avg_goals": round(sum(r["score_home"] + r["score_away"] for r in rows) / total, 2),
    }

    # === 半场规律（兼容 H/D/A 与 home/draw/away 两种格式）===
    ht_home = sum(1 for r in rows if _normalize_ht_result(r["ht_result"]) == "H")
    ht_draw = sum(1 for r in rows if _normalize_ht_result(r["ht_result"]) == "D")
    ht_away = sum(1 for r in rows if _normalize_ht_result(r["ht_result"]) == "A")
    ht_total = ht_home + ht_draw + ht_away
    halftime_stats = {
        "home": {"count": ht_home, "rate": round(ht_home / ht_total * 100, 1) if ht_total else 0},
        "draw": {"count": ht_draw, "rate": round(ht_draw / ht_total * 100, 1) if ht_total else 0},
        "away": {"count": ht_away, "rate": round(ht_away / ht_total * 100, 1) if ht_total else 0},
        "total": ht_total,
    }

    # === 进球分布 ===
    goal_dist = {}
    for r in rows:
        g = r["score_home"] + r["score_away"]
        goal_dist[g] = goal_dist.get(g, 0) + 1
    goals_distribution = [{"goals": k, "count": v, "rate": round(v / total * 100, 1)} for k, v in sorted(goal_dist.items())]

    conn.close()

    return {
        "total": total,
        "direction": direction_stats,
        "asian_handicap": ah_list,
        "over_under": over_under_stats,
        "halftime": halftime_stats,
        "goals_distribution": goals_distribution,
    }


@router.get("/odds-distribution")
def get_odds_distribution(
    odds_type: str = Query("home", description="赔率类型: home/draw/away"),
    step: float = Query(0.5, description="区间步长"),
    league: Optional[str] = Query(None, description="联赛ID"),
    seasons: Optional[str] = None,
    home_team: Optional[str] = None,
    away_team: Optional[str] = None,
    ah_handicap: Optional[float] = None,
):
    """赔率区间胜率分析"""
    conn = get_history_db(league)
    if not conn:
        return {"error": "历史数据库不存在"}

    c = conn.cursor()
    where, params = build_where_clause(
        seasons, home_team, away_team,
        ah_handicap=ah_handicap,
    )

    odds_field_map = {"home": "odd_home", "draw": "odd_draw", "away": "odd_away"}
    odds_field = odds_field_map.get(odds_type, "odd_home")

    rows = c.execute(
        f"SELECT {odds_field} as odds_val, score_home, score_away FROM matches WHERE {where} AND {odds_field} IS NOT NULL",
        params
    ).fetchall()

    if not rows:
        conn.close()
        return {"odds_type": odds_type, "step": step, "distribution": []}

    import math
    min_odds = math.floor(min(r["odds_val"] for r in rows) / step) * step
    max_odds = math.ceil(max(r["odds_val"] for r in rows) / step) * step

    distribution = []
    current = min_odds
    while current < max_odds:
        upper = current + step
        in_range = [r for r in rows if current <= r["odds_val"] < upper]
        count = len(in_range)

        if count > 0:
            if odds_type == "home":
                wins = sum(1 for r in in_range if r["score_home"] > r["score_away"])
            elif odds_type == "away":
                wins = sum(1 for r in in_range if r["score_home"] < r["score_away"])
            else:
                wins = sum(1 for r in in_range if r["score_home"] == r["score_away"])

            actual_rate = round(wins / count * 100, 1)
            mid_odds = (current + upper) / 2
            implied_rate = round(1 / mid_odds * 100, 1) if mid_odds > 0 else 0

            distribution.append({
                "range": f"{current:.2f}-{upper:.2f}",
                "range_min": round(current, 2),
                "range_max": round(upper, 2),
                "count": count,
                "wins": wins,
                "actual_rate": actual_rate,
                "implied_rate": implied_rate,
                "deviation": round(actual_rate - implied_rate, 1),
            })

        current = upper

    conn.close()

    return {
        "odds_type": odds_type,
        "step": step,
        "total_matches": len(rows),
        "distribution": distribution,
    }


@router.post("/ai-analyze")
def ai_analyze(
    league: Optional[str] = Query(None, description="联赛ID"),
):
    """AI自动分析历史数据规律"""
    conn = get_history_db(league)
    if not conn:
        return {"error": "历史数据库不存在"}
    
    c = conn.cursor()
    
    rows = c.execute(
        """SELECT score_home, score_away, odd_home, odd_draw, odd_away, 
               ht_result, ah_handicap, ah_home_odds, ah_away_odds, 
               home_team, away_team, season FROM matches 
               WHERE score_home IS NOT NULL AND odd_home IS NOT NULL"""
    ).fetchall()
    
    total = len(rows)
    if total == 0:
        conn.close()
        return {"error": "没有足够的数据进行分析"}
    
    findings = []
    
    # ========== 1. 赔率偏差分析 ==========
    odds_analysis = []
    for odds_type, odds_field, win_condition in [
        ("主胜", "odd_home", lambda r: r["score_home"] > r["score_away"]),
        ("平局", "odd_draw", lambda r: r["score_home"] == r["score_away"]),
        ("客胜", "odd_away", lambda r: r["score_home"] < r["score_away"]),
    ]:
        odds_rows = [(r[odds_field], r) for r in rows if r[odds_field] is not None]
        if not odds_rows:
            continue
        
        min_odds = min(r[0] for r in odds_rows)
        max_odds = max(r[0] for r in odds_rows)
        
        current = int(min_odds * 10) / 10
        step = 0.5
        
        best_deviation = 0
        best_range = None
        best_count = 0
        best_actual = 0
        best_implied = 0
        
        while current < max_odds:
            upper = current + step
            in_range = [r for val, r in odds_rows if current <= val < upper]
            count = len(in_range)
            
            if count >= 20:
                wins = sum(1 for r in in_range if win_condition(r))
                actual_rate = wins / count
                mid_odds = (current + upper) / 2
                implied_rate = 1 / mid_odds if mid_odds > 0 else 0
                deviation = actual_rate - implied_rate
                
                if abs(deviation) > abs(best_deviation):
                    best_deviation = deviation
                    best_range = f"{current:.2f}-{upper:.2f}"
                    best_count = count
                    best_actual = actual_rate
                    best_implied = implied_rate
            
            current = upper
        
        if best_range:
            odds_analysis.append({
                "type": odds_type,
                "range": best_range,
                "count": best_count,
                "actual_rate": round(best_actual * 100, 1),
                "implied_rate": round(best_implied * 100, 1),
                "deviation": round(best_deviation * 100, 1),
                "interpretation": get_interpretation(odds_type, best_deviation, best_count),
            })
    
    findings.append({
        "category": "赔率偏差",
        "icon": "💰",
        "description": "找出实际胜率与赔率隐含概率偏差最大的赔率区间",
        "items": odds_analysis,
    })
    
    # ========== 2. 亚盘规律分析 ==========
    ah_analysis = []
    ah_map = {}
    for r in rows:
        hc = r["ah_handicap"]
        if hc is None:
            continue
        if hc not in ah_map:
            ah_map[hc] = {"total": 0, "upper": 0, "lower": 0, "push": 0}
        ah_map[hc]["total"] += 1
        adjusted = r["score_home"] - hc
        if adjusted > r["score_away"]:
            ah_map[hc]["upper"] += 1
        elif adjusted < r["score_away"]:
            ah_map[hc]["lower"] += 1
        else:
            ah_map[hc]["push"] += 1
    
    for hc, stat in sorted(ah_map.items(), key=lambda x: x[1]["total"], reverse=True):
        if stat["total"] < 50:
            continue
        upper_rate = stat["upper"] / stat["total"]
        deviation = upper_rate - 0.5
        if abs(deviation) > 0.05:
            ah_analysis.append({
                "handicap": hc,
                "total": stat["total"],
                "upper_rate": round(upper_rate * 100, 1),
                "deviation": round(deviation * 100, 1),
                "interpretation": f"{'上盘' if deviation > 0 else '下盘'}胜率{upper_rate*100:.1f}%，{'值得投注上盘' if deviation > 0.05 else '值得投注下盘' if deviation < -0.05 else '正常'}",
            })
    
    findings.append({
        "category": "亚盘规律",
        "icon": "🎯",
        "description": "找出上盘/下盘胜率偏离50%的盘口",
        "items": ah_analysis[:5],
    })
    
    # ========== 3. 进球分布分析 ==========
    goal_dist = {}
    for r in rows:
        g = r["score_home"] + r["score_away"]
        goal_dist[g] = goal_dist.get(g, 0) + 1
    
    avg_goals = sum(g * c for g, c in goal_dist.items()) / total
    top_goals = sorted(goal_dist.items(), key=lambda x: x[1], reverse=True)[:3]
    goal_analysis = [
        {"goals": g, "count": c, "rate": round(c / total * 100, 1), "description": f"{g}球占比{c/total*100:.1f}%"}
        for g, c in top_goals
    ]
    over_rate = sum(1 for r in rows if r["score_home"] + r["score_away"] >= 3) / total
    
    findings.append({
        "category": "进球规律",
        "icon": "⚽",
        "description": f"场均{avg_goals:.2f}球，大球率{over_rate*100:.1f}%",
        "items": [
            {"avg_goals": round(avg_goals, 2), "over_rate": round(over_rate * 100, 1)},
            {"top_goals": goal_analysis},
        ],
    })
    
    # ========== 4. 冷门分析 ==========
    upsets = []
    for r in rows:
        if r["odd_home"] and r["odd_home"] < 1.8:
            if r["score_home"] < r["score_away"]:
                upsets.append({
                    "home_team": get_team_name_cn(r["home_team"]),
                    "away_team": get_team_name_cn(r["away_team"]),
                    "odds": r["odd_home"],
                    "score": f"{r['score_home']}:{r['score_away']}",
                })
    
    upset_total = sum(1 for r in rows if r["odd_home"] and r["odd_home"] < 1.8)
    upset_rate = len(upsets) / upset_total if upset_total > 0 else 0
    
    findings.append({
        "category": "冷门分析",
        "icon": "❄️",
        "description": f"低赔率方输球率{upset_rate*100:.1f}%",
        "items": [
            {"upset_rate": round(upset_rate * 100, 1), "upset_count": len(upsets)},
            {"recent_upsets": upsets[:5]},
        ],
    })
    
    # ========== 5. 主场优势分析 ==========
    home_wins = sum(1 for r in rows if r["score_home"] > r["score_away"])
    draws = sum(1 for r in rows if r["score_home"] == r["score_away"])
    away_wins = sum(1 for r in rows if r["score_home"] < r["score_away"])
    
    findings.append({
        "category": "主场优势",
        "icon": "🏠",
        "description": "分析主场优势程度",
        "items": [
            {"home_win_rate": round(home_wins / total * 100, 1)},
            {"draw_rate": round(draws / total * 100, 1)},
            {"away_win_rate": round(away_wins / total * 100, 1)},
            {"home_advantage": round((home_wins - away_wins) / total * 100, 1)},
        ],
    })
    
    # ========== 6. 综合建议 ==========
    suggestions = []
    
    for item in odds_analysis:
        if abs(item["deviation"]) > 5 and item["count"] >= 50:
            if item["deviation"] > 0:
                suggestions.append(
                    f"当{item['type']}赔率在{item['range']}区间时，实际胜率({item['actual_rate']}%)"
                    f"高于隐含概率({item['implied_rate']}%)，偏差+{item['deviation']}%，存在价值机会"
                )
            else:
                suggestions.append(
                    f"当{item['type']}赔率在{item['range']}区间时，实际胜率({item['actual_rate']}%)"
                    f"低于隐含概率({item['implied_rate']}%)，偏差{item['deviation']}%，需谨慎投注"
                )
    
    for item in ah_analysis[:2]:
        if abs(item["deviation"]) > 5:
            suggestions.append(
                f"亚盘{item['handicap']}盘口，上盘胜率{item['upper_rate']}%，"
                f"{'建议投注上盘' if item['deviation'] > 0 else '建议投注下盘'}"
            )
    
    findings.append({
        "category": "综合建议",
        "icon": "💡",
        "description": "基于数据分析的投资建议",
        "items": [{"suggestions": suggestions}] if suggestions else [{"suggestions": ["数据量不足以形成有效建议"]}],
    })
    
    conn.close()
    
    return {
        "total_matches": total,
        "findings": findings,
    }


def get_interpretation(odds_type: str, deviation: float, count: int) -> str:
    """根据偏差生成文字解读"""
    if deviation > 0.05:
        return f"实际胜率显著高于隐含概率，存在正向价值机会（{count}场比赛验证）"
    elif deviation > 0.02:
        return f"实际胜率略高于隐含概率，轻微价值机会"
    elif deviation < -0.05:
        return f"实际胜率显著低于隐含概率，庄家优势较大"
    elif deviation < -0.02:
        return f"实际胜率略低于隐含概率，冷门概率较高"
    else:
        return f"与赔率隐含概率基本一致，市场有效"
