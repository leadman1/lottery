"""
正确回测：用新规则重新计算所有历史预测
- 方向：保持原概率最高方向
- EV加权：只用于置信度计算
- 冷门反向：冷门EV>0时可选冷门
- EV门禁：置信度≥40% 且 0%<EV<25%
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
    min_cold_prob = config.get('min_cold_prob', 0.20)
    min_cold_ev = config.get('min_cold_ev', 0.0)
    min_ev = config.get('min_ev_threshold', 0.0)
    max_ev = config.get('max_ev_threshold', 0.25)
    min_conf = config.get('min_confidence_threshold', 0.40)
    
    print('=== EV门禁配置 ===')
    print(f'  min_confidence: {min_conf:.0%}')
    print(f'  min_ev: {min_ev:.0%}')
    print(f'  max_ev: {max_ev:.0%}')
    print(f'  min_cold_prob: {min_cold_prob:.0%}')
    print(f'  min_cold_ev: {min_cold_ev:.0%}')
    
    # 获取所有有预测方向的记录
    predictions = db.query(Prediction).filter(
        Prediction.predicted_direction.isnot(None)
    ).all()
    
    print(f'\n找到 {len(predictions)} 条预测记录')
    
    updated = 0
    cold_reversed = 0  # 冷门反向次数
    cold_hit = 0  # 冷门命中次数
    
    for pred in predictions:
        # 获取赔率
        odds = db.query(Odds).filter(Odds.match_id == pred.match_id).first()
        if not odds:
            continue
        
        # 获取三向概率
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
        
        # 跳过无效数据
        if any(p <= 0 for p in probs.values()) or any(o <= 0 for o in odds_vals.values()):
            continue
        
        # 计算各方向EV
        direction_evs = {}
        for dir_key in ['home', 'draw', 'away']:
            if odds_vals[dir_key] > 0:
                direction_evs[dir_key] = probs[dir_key] * odds_vals[dir_key] - 1
            else:
                direction_evs[dir_key] = -1
        
        # 基础方向：概率最高
        base_direction = max(probs, key=probs.get)
        base_prob = probs[base_direction]
        base_ev = direction_evs.get(base_direction, -1)
        
        # 识别冷门方向（概率最低的方向）
        cold_direction = min(probs, key=probs.get)
        cold_prob = probs[cold_direction]
        cold_ev = direction_evs.get(cold_direction, -1)
        
        # 冷门反向检查
        final_direction = base_direction
        final_ev = base_ev
        final_confidence = base_prob
        
        if cold_ev > min_cold_ev and cold_prob >= min_cold_prob:
            # 冷门有价值，推荐冷门
            final_direction = cold_direction
            final_ev = cold_ev
            final_confidence = min(cold_prob * (1 + cold_ev), 1.0)
            cold_reversed += 1
            if pred.is_correct and pred.is_correct == (cold_direction == base_direction):
                cold_hit += 1
        else:
            # 使用EV加权置信度
            if base_ev > 0:
                final_confidence = min(base_prob * (1 + base_ev), 1.0)
        
        # 确保置信度不超过1
        final_confidence = min(final_confidence, 1.0)
        
        # EV门禁检查
        ev_pass = (final_confidence >= min_conf and 
                   final_ev > min_ev and 
                   final_ev < max_ev)
        
        # 更新记录
        pred.ev = final_ev
        pred.confidence = final_confidence
        pred.ev_pass = ev_pass
        pred.predicted_direction = final_direction
        pred.recommendation = {
            'home': '主胜',
            'draw': '平局', 
            'away': '客胜'
        }.get(final_direction, '未知')
        
        updated += 1
    
    db.commit()
    
    print(f'\n更新完成: {updated} 条记录')
    print(f'冷门反向次数: {cold_reversed}')
    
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
