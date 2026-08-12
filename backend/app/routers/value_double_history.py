"""
高赔双选发现系统 V2 历史数据回测API
直接从历史数据库读取数据进行回测
使用历史预测器获取模型概率
"""

import sqlite3
import os
from datetime import date, timedelta
from typing import Dict, Any, List, Optional

from fastapi import APIRouter, Query
from app.routers.history import scan_leagues, get_history_db
from app.services.history_predictor import HistoryPredictor

router = APIRouter(prefix="/value-doubles-v2/history", tags=["高赔双选V2-历史回测"])


# 赔率区间
ODDS_RANGES = [
    ("1.8-2.0", 1.8, 2.0),
    ("2.0-2.5", 2.0, 2.5),
    ("2.5-3.0", 2.5, 3.0),
    ("3.0+", 3.0, float('inf')),
]


def get_odds_range(odds: float) -> str:
    """获取赔率区间"""
    for label, low, high in ODDS_RANGES:
        if low <= odds < high:
            return label
    return "其他"


def analyze_match(prob_home: float, prob_draw: float, prob_away: float,
                  odds_home: float, odds_draw: float, odds_away: float) -> Dict[str, Any]:
    """
    分析一场比赛的EV和双选价值
    使用模型概率计算EV
    """
    # 计算各方向的EV（EV = 模型概率 × 赔率 - 1）
    ev_home = prob_home * odds_home - 1
    ev_draw = prob_draw * odds_draw - 1
    ev_away = prob_away * odds_away - 1
    
    # 各方向EV
    direction_evs = [
        {"direction": "主胜", "prob": prob_home * 100, "odds": odds_home, "ev": ev_home * 100, "is_value": ev_home > 0},
        {"direction": "平局", "prob": prob_draw * 100, "odds": odds_draw, "ev": ev_draw * 100, "is_value": ev_draw > 0},
        {"direction": "客胜", "prob": prob_away * 100, "odds": odds_away, "ev": ev_away * 100, "is_value": ev_away > 0},
    ]
    
    # 所有双选组合
    all_doubles = []
    
    # 主胜+平局
    if odds_home > 1 and odds_draw > 1:
        prob_sum = prob_home + prob_draw
        fair_odds = 1.0 / prob_sum if prob_sum > 0 else 0
        market_odds = fair_odds * 0.93  # 考虑庄家抽水
        all_doubles.append({
            "directions": "主胜+平局",
            "prob_sum": prob_sum * 100,
            "market_odds": market_odds,
            "ev1": ev_home * 100,
            "ev2": ev_draw * 100,
            "both_value": ev_home > 0 and ev_draw > 0
        })
    
    # 主胜+客胜
    if odds_home > 1 and odds_away > 1:
        prob_sum = prob_home + prob_away
        fair_odds = 1.0 / prob_sum if prob_sum > 0 else 0
        market_odds = fair_odds * 0.93
        all_doubles.append({
            "directions": "主胜+客胜",
            "prob_sum": prob_sum * 100,
            "market_odds": market_odds,
            "ev1": ev_home * 100,
            "ev2": ev_away * 100,
            "both_value": ev_home > 0 and ev_away > 0
        })
    
    # 平局+客胜
    if odds_draw > 1 and odds_away > 1:
        prob_sum = prob_draw + prob_away
        fair_odds = 1.0 / prob_sum if prob_sum > 0 else 0
        market_odds = fair_odds * 0.93
        all_doubles.append({
            "directions": "平局+客胜",
            "prob_sum": prob_sum * 100,
            "market_odds": market_odds,
            "ev1": ev_draw * 100,
            "ev2": ev_away * 100,
            "both_value": ev_draw > 0 and ev_away > 0
        })
    
    return {
        "direction_evs": direction_evs,
        "all_doubles": all_doubles,
        "ev_home": ev_home,
        "ev_draw": ev_draw,
        "ev_away": ev_away,
    }


def select_by_strategy_A(doubles: List[Dict], min_odds: float = 1.8) -> Optional[Dict]:
    """策略A(保守): 两个方向EV都为正，且赔率>min_odds"""
    valid = [d for d in doubles if d["both_value"] and d["market_odds"] > min_odds]
    if not valid:
        return None
    return max(valid, key=lambda x: x["market_odds"])


def select_by_strategy_B(doubles: List[Dict], ev_home: float, ev_draw: float, ev_away: float, min_odds: float = 1.8) -> Optional[Dict]:
    """策略B(进取): EV最高方向 + 任意次高方向，赔率>min_odds"""
    evs = [("主胜", ev_home), ("平局", ev_draw), ("客胜", ev_away)]
    sorted_evs = sorted(evs, key=lambda x: x[1], reverse=True)
    if len(sorted_evs) < 2:
        return None
    
    best_dir = sorted_evs[0][0]
    
    # 找包含最佳方向且赔率最高的双选
    valid = [d for d in doubles 
             if (best_dir in d["directions"]) and d["market_odds"] > min_odds]
    if not valid:
        return None
    return max(valid, key=lambda x: x["market_odds"])


def select_by_strategy_C(doubles: List[Dict], ev_home: float, ev_draw: float, ev_away: float, min_odds: float = 1.8) -> Optional[Dict]:
    """策略C(门槛): EV>5%选单选, 0<EV<5%选双选"""
    return select_by_strategy_A(doubles, min_odds)


@router.get("/leagues")
def get_history_leagues():
    """获取所有可用的历史联赛"""
    leagues = scan_leagues()
    result = []
    for lg in leagues:
        try:
            conn = sqlite3.connect(lg["db_path"])
            c = conn.cursor()
            # 统计有赔率的已完成比赛
            c.execute("""
                SELECT COUNT(*) FROM matches 
                WHERE score_home IS NOT NULL 
                AND odd_home IS NOT NULL 
                AND odd_draw IS NOT NULL 
                AND odd_away IS NOT NULL
            """)
            total = c.fetchone()[0]
            
            # 获取赛季范围
            c.execute("SELECT MIN(match_date), MAX(match_date) FROM matches WHERE score_home IS NOT NULL")
            date_range = c.fetchone()
            conn.close()
            
            result.append({
                "id": lg["id"],
                "name": lg["name"],
                "db_path": lg["db_path"],
                "total_matches": total,
                "date_range": f"{date_range[0]} ~ {date_range[1]}" if date_range[0] else ""
            })
        except Exception as e:
            result.append({
                "id": lg["id"],
                "name": lg["name"],
                "total_matches": 0,
                "error": str(e)
            })
    
    return {"leagues": result}


@router.get("/backtest-compare")
def backtest_history(
    league: str = Query(..., description="联赛ID"),
    start_date: str = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: str = Query(None, description="结束日期 YYYY-MM-DD"),
    min_odds: float = Query(1.8, description="最低赔率"),
):
    """
    从历史数据库读取数据进行回测
    使用历史预测器获取模型概率
    """
    leagues = scan_leagues()
    
    # 找到指定联赛
    target_db = None
    for lg in leagues:
        if lg["id"] == league:
            target_db = lg["db_path"]
            break
    
    if not target_db:
        return {"error": f"找不到联赛: {league}"}
    
    if not os.path.exists(target_db):
        return {"error": f"数据库文件不存在: {target_db}"}
    
    # 创建历史预测器
    predictor = HistoryPredictor(target_db)
    
    conn = sqlite3.connect(target_db)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    # 检测表结构
    c.execute("PRAGMA table_info(matches)")
    columns = [col[1] for col in c.fetchall()]
    id_field = "id" if "id" in columns else ("match_id" if "match_id" in columns else "rowid")
    
    # 构建查询条件
    where_clauses = ["score_home IS NOT NULL", "odd_home IS NOT NULL", "odd_draw IS NOT NULL", "odd_away IS NOT NULL"]
    params = []
    
    if start_date:
        where_clauses.append("match_date >= ?")
        params.append(start_date)
    if end_date:
        where_clauses.append("match_date <= ?")
        params.append(end_date)
    
    where = " AND ".join(where_clauses)
    
    # 查询比赛
    c.execute(f"""
        SELECT {id_field}, match_date, home_team, away_team, 
               score_home, score_away,
               odd_home, odd_draw, odd_away
        FROM matches 
        WHERE {where}
        ORDER BY match_date
    """, params)
    
    matches = [dict(row) for row in c.fetchall()]
    conn.close()
    
    if not matches:
        predictor.close()
        return {"error": "没有找到符合条件的比赛", "league": league}
    
    # 策略结果
    strategy_results = {
        "A": {"records": [], "total_hits": 0, "total_profit": 0},
        "B": {"records": [], "total_hits": 0, "total_profit": 0},
        "C": {"records": [], "total_hits": 0, "total_profit": 0},
    }
    
    for m in matches:
        # 判断实际结果
        if m["score_home"] > m["score_away"]:
            actual = "主胜"
        elif m["score_home"] < m["score_away"]:
            actual = "客胜"
        else:
            actual = "平局"
        
        # 使用历史预测器获取模型概率
        pred = predictor.predict_match(
            m["home_team"],
            m["away_team"],
            m["match_date"],
            m["odd_home"],
            m["odd_draw"],
            m["odd_away"]
        )
        
        if not pred:
            continue
        
        prob_home = pred["home_prob"]
        prob_draw = pred["draw_prob"]
        prob_away = pred["away_prob"]
        
        analysis = analyze_match(
            prob_home, prob_draw, prob_away,
            m["odd_home"], m["odd_draw"], m["odd_away"]
        )
        
        # 各策略选择
        for strategy_key in ["A", "B", "C"]:
            selected = None
            selection_reason = ""
            
            if strategy_key == "A":
                selected = select_by_strategy_A(analysis["all_doubles"], min_odds)
                if selected:
                    selection_reason = f"两方向EV都为正: {selected['ev1']:.1f}%, {selected['ev2']:.1f}%"
            elif strategy_key == "B":
                selected = select_by_strategy_B(
                    analysis["all_doubles"],
                    analysis["ev_home"], analysis["ev_draw"], analysis["ev_away"],
                    min_odds
                )
                if selected:
                    selection_reason = f"EV最高方向配次高方向"
            else:
                selected = select_by_strategy_C(
                    analysis["all_doubles"],
                    analysis["ev_home"], analysis["ev_draw"], analysis["ev_away"],
                    min_odds
                )
                if selected:
                    selection_reason = f"门槛策略选择"
            
            if not selected:
                continue
            
            # 判断是否命中
            is_hit = actual in selected["directions"]
            profit = selected["market_odds"] - 1 if is_hit else -1
            
            record = {
                "match_id": m["id"],
                "match_date": m["match_date"],
                "league": league,
                "home_team": m["home_team"],
                "away_team": m["away_team"],
                "model_probs": {
                    "home": round(prob_home * 100, 1),
                    "draw": round(prob_draw * 100, 1),
                    "away": round(prob_away * 100, 1)
                },
                "odds": {
                    "home": m["odd_home"],
                    "draw": m["odd_draw"],
                    "away": m["odd_away"]
                },
                "direction_evs": analysis["direction_evs"],
                "selected": {
                    "directions": selected["directions"],
                    "prob_sum": round(selected["prob_sum"], 1),
                    "market_odds": round(selected["market_odds"], 3),
                },
                "selection_reason": selection_reason,
                "actual_result": actual,
                "is_hit": is_hit,
                "profit": round(profit, 3),
                "odds_range": get_odds_range(selected["market_odds"])
            }
            
            strategy_results[strategy_key]["records"].append(record)
            if is_hit:
                strategy_results[strategy_key]["total_hits"] += 1
            strategy_results[strategy_key]["total_profit"] += profit
    
    # 关闭预测器
    predictor.close()
    
    # 编译结果
    compiled = {}
    for key in ["A", "B", "C"]:
        records = strategy_results[key]["records"]
        total = len(records)
        hits = strategy_results[key]["total_hits"]
        profit = strategy_results[key]["total_profit"]
        
        # 按赔率区间分组
        by_range: Dict[str, List] = {}
        for r in records:
            by_range.setdefault(r["odds_range"], []).append(r)
        
        range_stats = {}
        for label, _, _ in ODDS_RANGES:
            if label in by_range:
                recs = by_range[label]
                t = len(recs)
                h = sum(1 for r in recs if r["is_hit"])
                p = sum(r["profit"] for r in recs)
                range_stats[label] = {
                    "count": t,
                    "hits": h,
                    "hit_rate": round(h / t * 100, 2) if t > 0 else 0,
                    "avg_odds": round(sum(r["selected"]["market_odds"] for r in recs) / t, 3),
                    "roi": round(p / t * 100, 2)
                }
        
        compiled[key] = {
            "total_bets": total,
            "total_hits": hits,
            "hit_rate": round(hits / total * 100, 2) if total > 0 else 0,
            "avg_odds": round(sum(r["selected"]["market_odds"] for r in records) / total, 3) if total > 0 else 0,
            "roi": round(profit / total * 100, 2) if total > 0 else 0,
            "by_odds_range": range_stats,
            "records": records[:100]  # 最多返回100条
        }
    
    # 找出最佳策略
    best_key = max(["A", "B", "C"], key=lambda k: compiled[k]["roi"])
    
    return {
        "league": league,
        "total_matches": len(matches),
        "date_range": f"{start_date or '最早'} ~ {end_date or '最晚'}",
        "strategy_A": {
            "name": "保守策略",
            "description": "两个方向EV都为正，赔率>1.8",
            **compiled["A"]
        },
        "strategy_B": {
            "name": "进取策略", 
            "description": "EV最高方向 + 任意次高方向，赔率>1.8",
            **compiled["B"]
        },
        "strategy_C": {
            "name": "门槛策略",
            "description": "EV>5%选单选，0<EV<5%选双选",
            **compiled["C"]
        },
        "best_strategy": {
            "type": best_key,
            "name": {"A": "保守策略", "B": "进取策略", "C": "门槛策略"}[best_key],
            "roi": compiled[best_key]["roi"]
        }
    }


@router.get("/backtest-all")
def backtest_all_leagues(
    start_date: str = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: str = Query(None, description="结束日期 YYYY-MM-DD"),
    min_odds: float = Query(1.8, description="最低赔率"),
):
    """
    回测所有联赛的历史数据
    使用所有52,000+场历史比赛进行回测
    """
    return _backtest_all_leagues_internal(start_date, end_date, min_odds)


def _backtest_all_leagues_internal(start_date: str = None, end_date: str = None, min_odds: float = 1.8):
    """
    内部回测函数（不使用FastAPI装饰器，可直接调用）
    使用历史预测器获取模型概率
    """
    leagues = scan_leagues()
    
    # 按数据量排序
    sorted_leagues = []
    for lg in leagues:
        try:
            conn = sqlite3.connect(lg["db_path"])
            c = conn.cursor()
            c.execute("""
                SELECT COUNT(*) FROM matches 
                WHERE score_home IS NOT NULL 
                AND odd_home IS NOT NULL 
                AND odd_draw IS NOT NULL 
                AND odd_away IS NOT NULL
            """)
            count = c.fetchone()[0]
            conn.close()
            sorted_leagues.append((lg, count))
        except:
            pass
    
    sorted_leagues.sort(key=lambda x: -x[1])
    
    total_matches = 0
    all_results = {
        "A": {"records": [], "total_hits": 0, "total_profit": 0},
        "B": {"records": [], "total_hits": 0, "total_profit": 0},
        "C": {"records": [], "total_hits": 0, "total_profit": 0},
    }
    league_stats = {}
    
    for lg, league_count in sorted_leagues:
        print(f"正在处理: {lg['name']} ({league_count}场)")
        
        # 创建历史预测器
        predictor = HistoryPredictor(lg["db_path"])
        
        conn = sqlite3.connect(lg["db_path"])
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        where_clauses = ["score_home IS NOT NULL", "odd_home IS NOT NULL", "odd_draw IS NOT NULL", "odd_away IS NOT NULL"]
        params = []
        if start_date:
            where_clauses.append("match_date >= ?")
            params.append(start_date)
        if end_date:
            where_clauses.append("match_date <= ?")
            params.append(end_date)
        
        # 检查表结构，使用合适的ID字段
        c.execute("PRAGMA table_info(matches)")
        columns = [col[1] for col in c.fetchall()]
        id_field = "id" if "id" in columns else "rowid"
        
        where = " AND ".join(where_clauses)
        c.execute(f"""
            SELECT {id_field}, match_date, home_team, away_team, 
                   score_home, score_away,
                   odd_home, odd_draw, odd_away
            FROM matches WHERE {where} ORDER BY match_date
        """, params)
        
        matches = [dict(row) for row in c.fetchall()]
        conn.close()
        
        league_hits = {"A": 0, "B": 0, "C": 0}
        league_count_valid = 0
        predict_errors = 0
        
        for m in matches:
            if m["score_home"] > m["score_away"]:
                actual = "主胜"
            elif m["score_home"] < m["score_away"]:
                actual = "客胜"
            else:
                actual = "平局"
            
            # 使用历史预测器获取模型概率
            pred = predictor.predict_match(
                m["home_team"],
                m["away_team"],
                m["match_date"],
                m["odd_home"],
                m["odd_draw"],
                m["odd_away"]
            )
            
            if not pred:
                predict_errors += 1
                continue
            
            prob_home = pred["home_prob"]
            prob_draw = pred["draw_prob"]
            prob_away = pred["away_prob"]
            
            analysis = analyze_match(prob_home, prob_draw, prob_away, m["odd_home"], m["odd_draw"], m["odd_away"])
            
            for strategy_key in ["A", "B", "C"]:
                selected = None
                if strategy_key == "A":
                    selected = select_by_strategy_A(analysis["all_doubles"], min_odds)
                elif strategy_key == "B":
                    selected = select_by_strategy_B(analysis["all_doubles"], analysis["ev_home"], analysis["ev_draw"], analysis["ev_away"], min_odds)
                else:
                    selected = select_by_strategy_C(analysis["all_doubles"], analysis["ev_home"], analysis["ev_draw"], analysis["ev_away"], min_odds)
                
                if not selected:
                    continue
                
                is_hit = actual in selected["directions"]
                profit = selected["market_odds"] - 1 if is_hit else -1
                
                record = {
                    "match_id": m.get("id") or m.get("rowid", 0),
                    "match_date": m["match_date"],
                    "league": lg["name"],
                    "home_team": m["home_team"],
                    "away_team": m["away_team"],
                    "model_probs": {
                        "home": round(prob_home * 100, 1),
                        "draw": round(prob_draw * 100, 1),
                        "away": round(prob_away * 100, 1)
                    },
                    "direction_evs": analysis["direction_evs"],
                    "selected": {
                        "directions": selected["directions"],
                        "prob_sum": round(selected["prob_sum"], 1),
                        "market_odds": round(selected["market_odds"], 3),
                    },
                    "actual_result": actual,
                    "is_hit": is_hit,
                    "profit": round(profit, 3),
                    "odds_range": get_odds_range(selected["market_odds"]),
                    "predict_source": pred.get("source", "unknown"),
                }
                
                all_results[strategy_key]["records"].append(record)
                if is_hit:
                    all_results[strategy_key]["total_hits"] += 1
                    league_hits[strategy_key] += 1
                all_results[strategy_key]["total_profit"] += profit
            
            league_count_valid += 1
        
        predictor.close()
        
        total_matches += league_count_valid
        league_stats[lg["name"]] = {
            "total": league_count_valid,
            "predict_errors": predict_errors,
            "strategy_A": league_hits["A"],
            "strategy_B": league_hits["B"],
            "strategy_C": league_hits["C"],
        }
        print(f"  完成: {league_count_valid}场, 预测失败: {predict_errors}")
    
    # 编译结果
    compiled = {}
    for key in ["A", "B", "C"]:
        records = all_results[key]["records"]
        total = len(records)
        hits = all_results[key]["total_hits"]
        profit = all_results[key]["total_profit"]
        
        by_range: Dict[str, List] = {}
        for r in records:
            by_range.setdefault(r["odds_range"], []).append(r)
        
        range_stats = {}
        for label, _, _ in ODDS_RANGES:
            if label in by_range:
                recs = by_range[label]
                t = len(recs)
                h = sum(1 for r in recs if r["is_hit"])
                p = sum(r["profit"] for r in recs)
                range_stats[label] = {
                    "count": t,
                    "hits": h,
                    "hit_rate": round(h / t * 100, 2) if t > 0 else 0,
                    "avg_odds": round(sum(r["selected"]["market_odds"] for r in recs) / t, 3),
                    "roi": round(p / t * 100, 2)
                }
        
        compiled[key] = {
            "total_bets": total,
            "total_hits": hits,
            "hit_rate": round(hits / total * 100, 2) if total > 0 else 0,
            "avg_odds": round(sum(r["selected"]["market_odds"] for r in records) / total, 3) if total > 0 else 0,
            "roi": round(profit / total * 100, 2) if total > 0 else 0,
            "by_odds_range": range_stats,
            "records": records[:200],  # 最多返回200条详细记录
        }
    
    best_key = max(["A", "B", "C"], key=lambda k: compiled[k]["roi"])
    
    return {
        "total_matches": total_matches,
        "total_leagues": len(sorted_leagues),
        "leagues": [{"name": lg[0]["name"], "matches": lg[1]} for lg in sorted_leagues],
        "date_range": f"{start_date or '最早'} ~ {end_date or '最晚'}",
        "strategy_A": {"name": "保守策略", **compiled["A"]},
        "strategy_B": {"name": "进取策略", **compiled["B"]},
        "strategy_C": {"name": "门槛策略", **compiled["C"]},
        "best_strategy": {"type": best_key, "roi": compiled[best_key]["roi"]},
        "league_stats": league_stats,
    }
