"""
回填现有预测记录的EV值
=====================
根据新的EV加权公式重新计算EV
EV = prob × odds - 1
"""

import sys
sys.path.insert(0, '.')

from app.database import SessionLocal
from app.models import Prediction, Odds
from collections import defaultdict


def backfill_ev():
    """回填现有预测记录的EV值"""
    
    db = SessionLocal()
    
    try:
        # 获取所有有预测方向的记录
        predictions = db.query(Prediction).filter(
            Prediction.predicted_direction.isnot(None)
        ).all()
        
        print(f"找到 {len(predictions)} 条预测记录需要回填EV")
        
        stats = defaultdict(int)
        updated = 0
        
        for pred in predictions:
            # 获取赔率
            odds = db.query(Odds).filter(Odds.match_id == pred.match_id).first()
            if not odds:
                stats["no_odds"] += 1
                continue
            
            # 根据预测方向获取赔率
            if pred.predicted_direction == "home_win":
                odds_val = odds.home_win
            elif pred.predicted_direction == "draw":
                odds_val = odds.draw
            elif pred.predicted_direction == "away_win":
                odds_val = odds.away_win
            else:
                stats["unknown_direction"] += 1
                continue
            
            if not odds_val or odds_val <= 0:
                stats["invalid_odds"] += 1
                continue
            
            # 获取概率
            if pred.predicted_direction == "home_win":
                prob = pred.home_win_prob
            elif pred.predicted_direction == "draw":
                prob = pred.draw_prob
            elif pred.predicted_direction == "away_win":
                prob = pred.away_win_prob
            else:
                continue
            
            if not prob or prob <= 0:
                stats["invalid_prob"] += 1
                continue
            
            # 计算EV
            ev = prob * odds_val - 1
            
            # 计算EV加权置信度
            if ev > 0:
                confidence = min(prob * (1 + ev), 1.0)
            else:
                confidence = prob
            
            # EV门禁
            ev_pass = (confidence >= 0.50 and ev > 0)
            
            # 更新记录
            pred.ev = ev
            pred.ev_pass = ev_pass
            
            updated += 1
            stats[f"ev_{'positive' if ev > 0 else 'negative'}"] += 1
            
            # EV分布
            ev_bucket = int(ev * 100) // 5
            stats[f"bucket_{ev_bucket}"] += 1
        
        db.commit()
        
        print(f"\n更新完成: {updated} 条记录")
        print("\n统计:")
        for key, value in sorted(stats.items()):
            print(f"  {key}: {value}")
        
        # 计算通过EV门禁的数量
        passing = sum(1 for p in predictions if p.ev_pass)
        print(f"\n通过EV门禁: {passing}/{len(predictions)} ({passing/len(predictions)*100:.1f}%)")
        
        return updated
        
    finally:
        db.close()


def analyze_by_params():
    """按参数分析命中率"""
    
    db = SessionLocal()
    
    try:
        # 获取有赛果且有EV的预测
        predictions = db.query(Prediction).join(Prediction.match).filter(
            Prediction.ev.isnot(None),
            Prediction.ev != 0,
            Prediction.ev_pass == True,
        ).all()
        
        print(f"\n通过EV门禁的预测: {len(predictions)} 条")
        
        # 按EV范围分析
        ev_ranges = [
            ("0~5%", 0, 0.05),
            ("5~10%", 0.05, 0.10),
            ("10~15%", 0.10, 0.15),
            ("15%+", 0.15, 999),
        ]
        
        print("\n按EV范围分析命中率:")
        print(f"{'范围':<12} {'数量':>6} {'命中':>6} {'命中率':>8} {'平均赔率':>10}")
        print("-" * 50)
        
        for name, min_ev, max_ev in ev_ranges:
            filtered = [p for p in predictions if min_ev <= p.ev < max_ev]
            if not filtered:
                continue
            
            won = sum(1 for p in filtered if p.is_correct == True)
            total = len(filtered)
            hit_rate = won / total if total > 0 else 0
            
            # 获取平均赔率
            odds_sum = 0
            odds_cnt = 0
            for p in filtered:
                odds = db.query(Odds).filter(Odds.match_id == p.match_id).first()
                if odds:
                    if p.predicted_direction == "home_win":
                        odds_sum += odds.home_win or 0
                    elif p.predicted_direction == "draw":
                        odds_sum += odds.draw or 0
                    elif p.predicted_direction == "away_win":
                        odds_sum += odds.away_win or 0
                    odds_cnt += 1
            
            avg_odds = odds_sum / odds_cnt if odds_cnt > 0 else 0
            print(f"{name:<12} {total:>6} {won:>6} {hit_rate:>7.1%} {avg_odds:>10.2f}")
        
        # 总体统计
        total = len(predictions)
        if total > 0:
            won = sum(1 for p in predictions if p.is_correct == True)
            hit_rate = won / total
            print(f"\n总计: {total}条, 命中{won}条, 命中率{hit_rate:.1%}")
        
    finally:
        db.close()


if __name__ == "__main__":
    backfill_ev()
    analyze_by_params()
