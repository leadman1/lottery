"""
回测：重新计算历史预测记录的EV值
"""
import sys
sys.path.insert(0, '.')

from app.database import SessionLocal
from app.models import Prediction, Odds
from app.services.prediction_engine import get_ev_config

db = SessionLocal()

try:
    # 获取EV配置
    config = get_ev_config()
    print('=== EV门禁配置 ===')
    for k, v in config.items():
        print(f'  {k}: {v}')
    
    # 获取所有有预测方向的记录
    predictions = db.query(Prediction).filter(
        Prediction.predicted_direction.isnot(None)
    ).all()
    
    print(f'\n找到 {len(predictions)} 条预测记录')
    
    updated = 0
    pass_count = 0
    
    for pred in predictions:
        # 获取赔率
        odds = db.query(Odds).filter(Odds.match_id == pred.match_id).first()
        if not odds:
            continue
        
        # 根据预测方向获取赔率和概率
        if pred.predicted_direction == "home_win":
            odds_val = odds.home_win
            prob = pred.home_win_prob
        elif pred.predicted_direction == "draw":
            odds_val = odds.draw
            prob = pred.draw_prob
        elif pred.predicted_direction == "away_win":
            odds_val = odds.away_win
            prob = pred.away_win_prob
        else:
            continue
        
        if not odds_val or not prob or odds_val <= 0 or prob <= 0:
            continue
        
        # 计算EV
        ev = prob * odds_val - 1
        
        # 更新EV
        pred.ev = ev
        
        # 计算EV加权置信度
        if ev > 0:
            confidence = min(prob * (1 + ev), 1.0)
        else:
            confidence = prob
        
        # EV门禁检查
        min_ev = config.get('min_ev_threshold', 0.0)
        max_ev = config.get('max_ev_threshold', 0.25)
        min_conf = config.get('min_confidence_threshold', 0.40)
        
        ev_pass = (confidence >= min_conf and ev > min_ev and ev < max_ev)
        pred.ev_pass = ev_pass
        
        if ev_pass:
            pass_count += 1
        updated += 1
    
    db.commit()
    
    print(f'\n更新完成: {updated} 条记录')
    print(f'通过EV门禁: {pass_count}/{updated} ({pass_count/updated*100:.1f}%)')
    
    # 按EV范围统计
    print('\n=== EV分布统计 ===')
    ranges = [
        ('EV < 0%', lambda p: p.ev < 0),
        ('0% <= EV < 10%', lambda p: 0 <= p.ev < 0.10),
        ('10% <= EV < 20%', lambda p: 0.10 <= p.ev < 0.20),
        ('20% <= EV < 25%', lambda p: 0.20 <= p.ev < 0.25),
        ('EV >= 25%', lambda p: p.ev >= 0.25),
    ]
    
    for name, cond in ranges:
        count = sum(1 for p in predictions if cond(p))
        hits = sum(1 for p in predictions if cond(p) and p.is_correct)
        rate = hits/count*100 if count > 0 else 0
        print(f'  {name}: {count}条, 命中率{hits}/{count}={rate:.1f}%')

finally:
    db.close()
