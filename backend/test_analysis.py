import sys
sys.path.insert(0, '.')
from app.database import SessionLocal
from app.models.prediction import Prediction
import json

db = SessionLocal()
try:
    # 查询记录
    pred = db.query(Prediction).filter(Prediction.match_id == 176).first()
    if not pred:
        print("记录不存在")
    else:
        print(f"找到记录 ID: {pred.id}")
        print(f"字段 elo_prob_home: {pred.elo_prob_home}")
        print(f"字段 elo_prob_draw: {pred.elo_prob_draw}")
        print(f"字段 elo_prob_away: {pred.elo_prob_away}")
except Exception as e:
    print(f"错误: {e}")
    import traceback
    traceback.print_exc()
finally:
    db.close()
