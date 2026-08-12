"""
重新计算所有历史预测的置信度
使用当前代码的EV加权置信度公式
"""
import sys
sys.path.insert(0, '.')

from app.database import SessionLocal
from app.models import Prediction, Odds
from app.services.prediction_engine import get_ev_config

db = SessionLocal()

try:
    config = get_ev_config()
    print('=== 重新计算置信度 ===')
    print(f'EV配置: {config}')
    
    # 获取所有预测
    predictions = db.query(Prediction).all()
    
    updated = 0
    results = []
    
    for pred in predictions:
        odds = db.query(Odds).filter(Odds.match_id == pred.match_id).first()
        if not odds:
            continue
        
        probs = {
            'home': pred.home_win_prob or 0,
            'draw': pred.draw_prob or 0,
            'away': pred.away_win_prob or 0,
        }
        
        # 计算各方向EV
        evs = {}
        for direction in ['home', 'draw', 'away']:
            prob = probs[direction]
            if direction == 'home':
                odds_val = odds.home_win or 0
            elif direction == 'draw':
                odds_val = odds.draw or 0
            else:
                odds_val = odds.away_win or 0
            
            if odds_val > 0:
                ev = prob * odds_val - 1
            else:
                ev = -1
            evs[direction] = ev
        
        # 选择EV最优方向
        best_dir = max(evs, key=evs.get)
        best_ev = evs[best_dir]
        best_prob = probs[best_dir]
        
        # 计算新置信度
        if best_ev > 0:
            new_confidence = min(best_prob * (1 + best_ev), 1.0)
        else:
            new_confidence = best_prob
        
        # EV门禁检查
        min_ev = config.get('min_ev_threshold', 0.0)
        max_ev = config.get('max_ev_threshold', 0.25)
        min_conf = config.get('min_confidence_threshold', 0.40)
        ev_pass = (new_confidence >= min_conf and best_ev > min_ev and best_ev < max_ev)
        
        # 更新记录
        old_conf = pred.confidence or 0
        pred.confidence = round(new_confidence, 4)
        pred.ev = round(best_ev, 4)
        pred.ev_pass = ev_pass
        pred.predicted_direction = best_dir
        
        results.append({
            'id': pred.id,
            'match_id': pred.match_id,
            'old_conf': old_conf,
            'new_conf': new_confidence,
            'ev': best_ev,
            'ev_pass': ev_pass,
            'direction': best_dir,
        })
        updated += 1
    
    db.commit()
    
    print(f'\n更新了 {updated} 条记录')
    
    # 显示高置信度记录
    print('\n=== 置信度>=50%的记录 ===')
    high_conf = [r for r in results if r['new_conf'] >= 0.5]
    high_conf.sort(key=lambda x: x['new_conf'], reverse=True)
    
    for r in high_conf[:10]:
        print(f"ID={r['id']:4d} Dir={r['direction']:5s} 置信度={r['new_conf']*100:5.1f}% EV={r['ev']*100:6.1f}% 通过={r['ev_pass']}")

finally:
    db.close()
