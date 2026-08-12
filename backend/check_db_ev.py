"""检查数据库中的ev字段"""
import sys
sys.path.insert(0, '.')
from app.database import SessionLocal
from app.models import Prediction

db = SessionLocal()
try:
    # 检查数据库中的预测记录
    preds = db.query(Prediction).filter(
        Prediction.predicted_direction.isnot(None)
    ).limit(5).all()
    
    print(f"Found {len(preds)} predictions")
    for p in preds:
        print(f"ID={p.id}, ev={p.ev}, ev_pass={p.ev_pass}")
finally:
    db.close()
