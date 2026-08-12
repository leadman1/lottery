"""
回测 v4：新冷门加权逻辑
- 方向：保持概率最高方向
- EV加权置信度
- 冷门加权：降低置信度10%（不反向）
- EV门禁
"""
import sys
sys.path.insert(0, '.')

from app.database import SessionLocal
from app.models import Prediction, Odds
from app.services.prediction_engine import get_ev_config

db = SessionLocal()

try:
    config = get_ev_config()
    min_cold_prob = config.get('min_cold_prob', 0.20)
    min_cold_ev = config.get('min_cold_ev', 0.0)
    min_ev = config.get('min_ev_threshold', 0.0)
    max_ev = config.get('max_ev_threshold', 0.25)
    min_conf = config.get('min_confidence_threshold', 0.40)
    cold_penalty = 0.10  # 冷门惩罚10%
    
    print('=== 冷门加权回测 ===')
    print(f'冷门惩罚: {cold_penalty*100:.0f}%')
    
    predictions = db.query(Prediction).filter(
        Prediction.predicted_direction.isnot(None)
    ).all()
    
    print(f'总记录: {len(predictions)}条')
    
    updated = 0
    cold_weighted = 0  # 冷门加权次数
    
    for pred in predictions:
        odds = db.query(Odds).filter(Odds.match_id == pred.match_id).first()
        if not odds:
            continue
        
        probs = {
            'home': pred.home_win_prob or 0,
            'draw': pred.draw_prob or 0,
            'away': pred.away_win_prob or 0,
        }
        odds_vals = {
            'home': odds.home_win or 0,
            'draw': odds.draw or 0,
            'away': odds.away_win or 0,
        }
        
        if any(p <= 0 for p in probs.values()) or any(o <= 0 for o in odds_vals.values()):
            continue
        
        # 计算各方向EV
        direction_evs = {}
        for dir_key in ['home', 'draw', 'away']:
            if odds_vals[dir_key] > 0:
                direction_evs[dir_key] = probs[dir_key] * odds_vals[dir_key] - 1
            else:
                direction_evs[dir_key] = -1
        
        # 选择EV最优方向
        best_ev_dir = max(direction_evs, key=direction_evs.get)
        best_ev = direction_evs[best_ev_dir]
        best_prob = probs[best_ev_dir]
        
        # 冷门检测
        cold_dir = min(probs, key=probs.get)
        cold_prob = probs[cold_dir]
        cold_ev = direction_evs.get(cold_dir, -1)
        
        # 计算EV加权置信度
        if best_ev > 0:
            confidence = min(best_prob * (1 + best_ev), 1.0)
        else:
            confidence = best_prob
        
        # 冷门加权：降低置信度
        if cold_ev > min_cold_ev and cold_prob >= min_cold_prob:
            confidence = confidence * (1 - cold_penalty)
            cold_weighted += 1
        
        # EV门禁检查
        ev_pass = (confidence >= min_conf and 
                   best_ev > min_ev and 
                   best_ev < max_ev)
        
        # 更新
        pred.ev = best_ev
        pred.confidence = confidence
        pred.ev_pass = ev_pass
        
        updated += 1
    
    db.commit()
    
    print(f'\n更新完成: {updated}条')
    print(f'冷门加权次数: {cold_weighted}')
    
    # 统计
    pass_count = sum(1 for p in predictions if p.ev_pass)
    print(f'通过EV门禁: {pass_count}/{updated} ({pass_count/updated*100:.1f}%)')
    
    # 按EV范围统计
    print('\n=== EV分布统计 ===')
    ranges = [
        ('全部', lambda p: True),
        ('EV < 0%', lambda p: p.ev < 0),
        ('0% <= EV < 10%', lambda p: 0 <= p.ev < 0.10),
        ('10% <= EV < 20%', lambda p: 0.10 <= p.ev < 0.20),
        ('20% <= EV < 25%', lambda p: 0.20 <= p.ev < 0.25),
        ('EV >= 25%', lambda p: p.ev >= 0.25),
    ]
    
    for name, cond in ranges:
        preds = [p for p in predictions if cond(p)]
        count = len(preds)
        if count == 0:
            continue
        hits = sum(1 for p in preds if p.is_correct)
        rate = hits/count*100 if count > 0 else 0
        print(f'  {name}: {count}条, 命中率{hits}/{count}={rate:.1f}%')
    
    # EV门禁统计
    ev_preds = [p for p in predictions if p.ev_pass]
    if ev_preds:
        count = len(ev_preds)
        hits = sum(1 for p in ev_preds if p.is_correct)
        rate = hits/count*100 if count > 0 else 0
        print(f'\nEV门禁通过: {count}条, 命中率{hits}/{count}={rate:.1f}%')

finally:
    db.close()
