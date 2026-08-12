"""
EV加权置信度简化回测脚本
======================
直接测试新的置信度计算逻辑
"""

import sys
sys.path.insert(0, '.')

from app.database import SessionLocal
from app.models import Match, Odds, Prediction
from app.services.prediction_engine import PredictionEngine
from datetime import date
from collections import defaultdict
import json


def backtest_ev_weighted(
    league: str = "挪超",
    start_date: str = "2024-01-01",
    end_date: str = "2025-12-31",
    min_ev: float = 0.0,
    min_confidence: float = 0.50,
) -> dict:
    """回测EV加权置信度逻辑"""
    
    db = SessionLocal()
    
    try:
        # 获取有预测记录且有赛果的比赛
        predictions = db.query(Prediction).join(Match).filter(
            Match.league == league,
            Match.match_time >= start_date,
            Match.match_time <= end_date + " 23:59:59",
            Match.home_score.isnot(None),
            Prediction.ev.isnot(None),  # 需要EV字段
        ).all()
        
        print(f"找到 {len(predictions)} 条预测记录")
        
        results = {
            "total": len(predictions),
            "recommended": 0,
            "won": 0,
            "lost": 0,
            "direction_stats": defaultdict(lambda: {"total": 0, "won": 0, "ev_sum": 0.0}),
        }
        
        for pred in predictions:
            match = pred.match
            
            # 获取实际结果
            actual_dir = "home" if match.home_score > match.away_score else \
                        "away" if match.home_score < match.away_score else "draw"
            
            # 获取EV
            ev = pred.ev or 0
            confidence = pred.confidence or 0
            
            # 统计所有预测的方向分布
            results["direction_stats"][pred.predicted_direction]["total"] += 1
            results["direction_stats"][pred.predicted_direction]["ev_sum"] += ev
            
            # EV门禁检查
            ev_pass = (confidence >= min_confidence and ev > min_ev)
            
            if ev_pass:
                results["recommended"] += 1
                
                # 判断是否命中
                if pred.predicted_direction == actual_dir:
                    results["won"] += 1
                    results["direction_stats"][pred.predicted_direction]["won"] += 1
                else:
                    results["lost"] += 1
        
        # 计算统计
        if results["recommended"] > 0:
            hit_rate = results["won"] / results["recommended"]
        else:
            hit_rate = 0
        
        return {
            "total_matches": results["total"],
            "recommended": results["recommended"],
            "won": results["won"],
            "lost": results["lost"],
            "hit_rate": hit_rate,
            "direction_stats": {
                d: {
                    "total": s["total"],
                    "won": s["won"],
                    "hit_rate": s["won"] / max(s["total"], 1),
                    "avg_ev": s["ev_sum"] / max(s["total"], 1),
                }
                for d, s in results["direction_stats"].items()
            },
        }
        
    finally:
        db.close()


def grid_search_params():
    """网格搜索最优参数"""
    print("=" * 60)
    print("EV加权置信度参数网格搜索")
    print("=" * 60)
    
    leagues = ["挪超", "K1"]
    
    results = []
    
    # 参数网格
    min_ev_values = [-0.05, 0.0, 0.05, 0.10, 0.15]
    min_confidence_values = [0.40, 0.45, 0.50, 0.55, 0.60]
    
    for league in leagues:
        for min_ev in min_ev_values:
            for min_conf in min_confidence_values:
                print(f"\n测试: {league} | min_ev={min_ev:+.0%} | min_conf={min_conf:.0%}")
                
                result = backtest_ev_weighted(
                    league=league,
                    start_date="2024-01-01",
                    end_date="2025-12-31",
                    min_ev=min_ev,
                    min_confidence=min_conf,
                )
                
                results.append({
                    "league": league,
                    "min_ev": min_ev,
                    "min_confidence": min_conf,
                    **result,
                })
                
                print(f"  推荐: {result['recommended']}/{result['total_matches']} "
                      f"({result['recommended']/max(result['total_matches'],1):.1%})")
                print(f"  命中率: {result['hit_rate']:.1%}")
                for d, s in result["direction_stats"].items():
                    if s["total"] > 0:
                        print(f"    {d}: {s['total']}场, 命中率{s['hit_rate']:.1%}, 平均EV={s['avg_ev']:+.2%}")
    
    # 找出最优参数
    print("\n" + "=" * 60)
    print("最优参数组合（按命中率排序，推荐数>=5）")
    print("=" * 60)
    
    # 过滤掉推荐数太少的
    filtered = [r for r in results if r["recommended"] >= 5]
    filtered.sort(key=lambda x: (x["hit_rate"], x["recommended"]), reverse=True)
    
    for r in filtered[:20]:
        # 计算理论ROI
        avg_ev = sum(
            s["avg_ev"] * s["total"]
            for s in r["direction_stats"].values()
        ) / max(r["recommended"], 1)
        roi = r["hit_rate"] * (1 + avg_ev) - (1 - r["hit_rate"])
        
        print(f"{r['league']:>6} | min_ev={r['min_ev']:>+6.0%} | min_conf={r['min_confidence']:>5.0%} | "
              f"推荐={r['recommended']:>4} | 命中率={r['hit_rate']:>6.1%} | ROI={roi:>+6.1%}")
    
    return results


if __name__ == "__main__":
    results = grid_search_params()
    
    # 保存结果
    with open("ev_backtest_results.json", "w", encoding="utf-8") as f:
        serializable = []
        for r in results:
            serializable.append({
                "league": r["league"],
                "min_ev": float(r["min_ev"]),
                "min_confidence": float(r["min_confidence"]),
                "total_matches": r["total_matches"],
                "recommended": r["recommended"],
                "won": r["won"],
                "lost": r["lost"],
                "hit_rate": float(r["hit_rate"]),
            })
        json.dump(serializable, f, ensure_ascii=False, indent=2)
    
    print("\n结果已保存到 ev_backtest_results.json")
