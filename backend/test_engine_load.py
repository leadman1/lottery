"""测试PredictionEngine加载"""
import sys
sys.path.insert(0, '.')

from app.services.prediction_engine import PredictionEngine, get_ev_config

try:
    engine = PredictionEngine('挪超')
    print('PredictionEngine init OK')
    cfg = get_ev_config()
    print(f'EV config: {cfg}')
except Exception as e:
    print(f'Error: {e}')
    import traceback
    traceback.print_exc()
