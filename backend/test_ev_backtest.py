"""
EV加权置信度回测脚本
==================
测试新的置信度计算逻辑：
- 置信度 = 模型概率 × EV系数
- EV系数 = 1 + max(0, EV)
- EV门禁：置信度>50% 且 EV>0 才推荐
"""

import sys
sys.path.insert(0, '.')

from app.services.backtest.plugins.predictors.real_engine_predictor import RealEnginePredictor
from app.services.backtest.plugins.data_sources.history_db import HistoryDataSource
from app.services.backtest.core.engine import BacktestCore
from app.services.backtest.core.config import BacktestConfig, FilterConfig
from app.database import SessionLocal
from app.models import Match, Odds
from datetime import date, timedelta
from collections import defaultdict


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
        # 获取历史数据
        data_source = HistoryDataSource()
        matches = data_source.get_matches(
            db=db,
            league=league,
            start_date=date.fromisoformat(start_date),
            end_date=date.fromisoformat(end_date),
        )
        
        # 只保留有赔率和赛果的比赛
        valid_matches = []
        for m in matches:
            if m.home_score is None or m.away_score is None:
                continue
            odds = db.query(Odds).filter(Odds.match_id == m.id).first()
            if not odds or not odds.home_win:
                continue
            valid_matches.append(m)
        
        print(f"有效比赛数: {len(valid_matches)}")
        
        # 使用新逻辑进行预测
        predictor = RealEnginePredictor()
        
        results = {
            "total": 0,
            "recommended": 0,
            "won": 0,
            "lost": 0,
            "ev_distribution": defaultdict(int),
            "confidence_distribution": defaultdict(int),
            "direction_stats": defaultdict(lambda: {"total": 0, "won": 0, "ev_sum": 0.0}),
        }
        
        for match in valid_matches:
            # 获取赔率
            odds = db.query(Odds).filter(Odds.match_id == match.id).first()
            
            # 创建快照
            snapshot = type('MatchSnapshot', (), {
                'match_id': match.id,
                'league': match.league,
                'match_date': match.match_time.date() if match.match_time else None,
                'elo_home': match.home_team.elo_rating if match.home_team else 1500,
                'elo_away': match.away_team.elo_rating if match.away_team else 1500,
                'odds_home': odds.home_win if odds else None,
                'odds_draw': odds.draw if odds else None,
                'odds_away': odds.away_win if odds else None,
                'h2h_records': [],
                'home_recent_form': 0,
                'away_recent_form': 0,
            })()
            
            # 预测
            prediction = predictor.predict(snapshot, {})
            
            # 获取实际结果
            actual_dir = "home" if match.home_score > match.away_score else \
                        "away" if match.home_score < match.away_score else "draw"
            
            results["total"] += 1
            
            # 统计所有预测的方向分布
            results["direction_stats"][prediction.recommended]["total"] += 1
            results["direction_stats"][prediction.recommended]["ev_sum"] += prediction.value_ev or 0
            
            ev = prediction.value_ev or 0
            results["ev_distribution"][f"{int(ev * 100)}%"] += 1
            results["confidence_distribution"][f"{int(prediction.confidence * 100)}%"] += 1
            
            # EV门禁检查
            ev_pass = (prediction.confidence >= min_confidence and ev > min_ev)
            
            if ev_pass:
                results["recommended"] += 1
                
                # 判断是否命中
                if prediction.recommended == actual_dir:
                    results["won"] += 1
                    results["direction_stats"][prediction.recommended]["won"] += 1
                else:
                    results["lost"] += 1
        
        # 计算统计
        if results["recommended"] > 0:
            hit_rate = results["won"] / results["recommended"]
            avg_ev = sum(
                results["direction_stats"][d]["ev_sum"] / max(results["direction_stats"][d]["total"], 1)
                for d in results["direction_stats"]
            ) / max(len(results["direction_stats"]), 1)
        else:
            hit_rate = 0
            avg_ev = 0
        
        return {
            "total_matches": results["total"],
            "recommended": results["recommended"],
            "won": results["won"],
            "lost": results["lost"],
            "hit_rate": hit_rate,
            "avg_ev": avg_ev,
            "ev_distribution": dict(results["ev_distribution"]),
            "confidence_distribution": dict(results["confidence_distribution"]),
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
    
    leagues = ["挪超", "K1", "K2"]
    
    results = []
    
    # 参数网格
    min_ev_values = [-0.05, 0.0, 0.05, 0.10]
    min_confidence_values = [0.40, 0.45, 0.50, 0.55, 0.60]
    
    for league in leagues:
        for min_ev in min_ev_values:
            for min_conf in min_confidence_values:
                print(f"\n测试: {league} | min_ev={min_ev:.0%} | min_conf={min_conf:.0%}")
                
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
                print(f"  平均EV: {result['avg_ev']:.2%}")
    
    # 找出最优参数
    print("\n" + "=" * 60)
    print("最优参数组合（按命中率排序）")
    print("=" * 60)
    
    # 过滤掉推荐数太少的
    filtered = [r for r in results if r["recommended"] >= 10]
    filtered.sort(key=lambda x: (x["hit_rate"], x["recommended"]), reverse=True)
    
    for r in filtered[:15]:
        roi = r["hit_rate"] * (1 + r["avg_ev"]) - (1 - r["hit_rate"])
        print(f"{r['league']:>6} | min_ev={r['min_ev']:>+5.0%} | min_conf={r['min_confidence']:>5.0%} | "
              f"推荐={r['recommended']:>4} | 命中率={r['hit_rate']:>6.1%} | 平均EV={r['avg_ev']:>+6.2%} | ROI={roi:>+6.1%}")
    
    return results


if __name__ == "__main__":
    import json
    
    results = grid_search_params()
    
    # 保存结果
    with open("ev_backtest_results.json", "w", encoding="utf-8") as f:
        # 转换为可序列化格式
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
                "avg_ev": float(r["avg_ev"]),
            })
        json.dump(serializable, f, ensure_ascii=False, indent=2)
    
    print("\n结果已保存到 ev_backtest_results.json")
