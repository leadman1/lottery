"""详细测试API和ev计算"""
import requests
import sys
sys.path.insert(0, '.')

from app.services.prediction_engine import PredictionEngine

# 测试引擎是否正确返回ev
try:
    engine = PredictionEngine('挪超')
    print(f'Engine params: {type(engine.params)}')
    
    # 检查_check_confidence_gate_v2方法
    result = engine._check_confidence_gate_v2(0.45, 0.10)
    print(f'Gate check result: {result}')
    
    # 检查get_ev_config
    from app.services.prediction_engine import get_ev_config
    cfg = get_ev_config()
    print(f'EV Config: {cfg}')
    
except Exception as e:
    print(f'Error: {e}')
    import traceback
    traceback.print_exc()

# 测试API
print('\n--- API Test ---')
try:
    response = requests.post('http://localhost:8000/api/predictions/predict-all', timeout=60)
    print(f'Status: {response.status_code}')
    data = response.json()
    predictions = data.get('predictions', [])
    print(f'Predictions count: {len(predictions)}')
    for p in predictions[:3]:
        print(f'  id={p.get("id")}, ev={p.get("ev")}, ev_pass={p.get("ev_pass")}')
except Exception as e:
    print(f'API Error: {e}')
