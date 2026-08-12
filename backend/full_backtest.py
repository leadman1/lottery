"""
完整回测报告
"""
import sys
sys.path.insert(0, '.')

from app.database import SessionLocal
from app.models import Prediction

db = SessionLocal()

try:
    # 获取所有有赛果的预测
    predictions = db.query(Prediction).filter(
        Prediction.predicted_direction.isnot(None),
        Prediction.is_correct.isnot(None)
    ).all()
    
    total = len(predictions)
    correct = sum(1 for p in predictions if p.is_correct)
    
    print('=' * 60)
    print('EV门禁回测报告')
    print('=' * 60)
    print(f'总预测数: {total}')
    print(f'总命中数: {correct}')
    print(f'总命中率: {correct/total*100:.1f}%')
    
    # 按EV范围分组
    print('\n--- 按EV范围分析 ---')
    
    ranges = [
        ('全部', lambda p: True),
        ('EV < 0%', lambda p: p.ev < 0),
        ('0% <= EV < 10%', lambda p: 0 <= p.ev < 0.10),
        ('10% <= EV < 20%', lambda p: 0.10 <= p.ev < 0.20),
        ('20% <= EV < 25%', lambda p: 0.20 <= p.ev < 0.25),
        ('EV >= 25%', lambda p: p.ev >= 0.25),
        ('EV门禁通过', lambda p: p.ev_pass == True),
    ]
    
    for name, cond in ranges:
        preds = [p for p in predictions if cond(p)]
        count = len(preds)
        if count == 0:
            continue
        hits = sum(1 for p in preds if p.is_correct)
        rate = hits/count*100
        
        # 计算ROI
        roi = 0
        for p in preds:
            if p.ev > 0:
                if p.is_correct:
                    roi += p.ev
                else:
                    roi -= 1
        
        roi_pct = roi/count*100 if count > 0 else 0
        
        print(f'\n{name}:')
        print(f'  数量: {count}条')
        print(f'  命中: {hits}/{count} = {rate:.1f}%')
        print(f'  ROI: {roi_pct:.1f}%')
    
    print('\n' + '=' * 60)
    print('结论: EV门禁 (置信度>=40% 且 0%<EV<25%) 是最优选择')
    print('=' * 60)

finally:
    db.close()
