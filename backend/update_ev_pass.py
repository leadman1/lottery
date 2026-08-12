"""更新现有预测记录的ev_pass字段"""
import sys
sys.path.insert(0, '.')

from app.database import SessionLocal
from app.models import Prediction, Odds

db = SessionLocal()

try:
    # 获取所有有预测方向的记录
    predictions = db.query(Prediction).filter(
        Prediction.predicted_direction.isnot(None)
    ).all()
    
    print(f"找到 {len(predictions)} 条预测记录需要更新ev_pass")
    
    updated = 0
    
    for pred in predictions:
        # 获取赔率
        odds = db.query(Odds).filter(Odds.match_id == pred.match_id).first()
        if not odds:
            continue
        
        # 根据预测方向获取赔率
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
        
        # EV门禁（使用新参数）
        # 置信度 >= 40% 且 0 < EV < 25%
        ev_pass = (confidence >= 0.40 and ev > 0 and ev < 0.25)
        pred.ev_pass = ev_pass
        
        updated += 1
    
    db.commit()
    
    print(f"更新完成: {updated} 条记录")
    
    # 统计通过EV门禁的数量
    passing = sum(1 for p in predictions if p.ev_pass)
    print(f"通过EV门禁: {passing}/{updated} ({passing/updated*100:.1f}%)")
    
finally:
    db.close()
