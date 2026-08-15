import sys
sys.path.insert(0, '.')
from app.database import SessionLocal
from app.models.prediction import Prediction
from app.routers.prediction import _format_analysis_response

db = SessionLocal()
try:
    # 查询记录
    pred = db.query(Prediction).filter(Prediction.match_id == 176).first()
    if not pred:
        print("记录不存在")
    else:
        print("调用 _format_analysis_response...")
        result = _format_analysis_response(pred)
        print("成功!")
        print("Keys:", list(result.keys())[:5])
except Exception as e:
    print(f"错误: {e}")
    import traceback
    traceback.print_exc()
finally:
    db.close()
