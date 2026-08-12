"""
对比分析：原方向 vs 冷门反向
"""
import sys
sys.path.insert(0, '.')

from app.database import SessionLocal
from app.models import Prediction, Odds

db = SessionLocal()

try:
    predictions = db.query(Prediction).filter(
        Prediction.predicted_direction.isnot(None),
        Prediction.is_correct.isnot(None)
    ).all()
    
    total = len(predictions)
    print(f'有赛果预测: {total}条')
    
    # 对比分析
    cold_reversed = 0
    cold_hits = 0
    cold_correct = 0  # 反向后命中
    
    for pred in predictions:
        odds = db.query(Odds).filter(Odds.match_id == pred.match_id).first()
        if not odds:
            continue
        
        probs = {
            'home': pred.home_win_prob or 0,
            'draw': pred.draw_prob or 0,
            'away': pred.away_win_prob or 0,
        }
        
        # 原方向
        old_dir = pred.predicted_direction
        old_hit = pred.is_correct
        
        # 新方向（冷门）
        cold_dir = min(probs, key=probs.get)
        cold_prob = probs[cold_dir]
        
        if cold_prob >= 0.20:  # 冷门概率>=20%
            cold_reversed += 1
            if old_hit:
                cold_hits += 1
            # 反向后的命中判断
            if cold_dir == old_dir:
                cold_correct += 1
    
    print(f'\n冷门反向分析（冷门概率>=20%）:')
    print(f'  可反向次数: {cold_reversed}')
    print(f'  原方向命中: {cold_hits}/{cold_reversed} = {cold_hits/cold_reversed*100:.1f}%')
    print(f'  反向后命中: {cold_correct}/{cold_reversed} = {cold_correct/cold_reversed*100:.1f}%')
    
    # 统计原方向命中率
    old_hits = sum(1 for p in predictions if p.is_correct)
    print(f'\n原方向命中率: {old_hits}/{total} = {old_hits/total*100:.1f}%')
    
finally:
    db.close()
