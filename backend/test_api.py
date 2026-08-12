"""测试API端点"""
import requests
import sys
sys.path.insert(0, '.')

try:
    response = requests.post('http://localhost:8000/api/predictions/predict-all', timeout=60)
    print(f'Status: {response.status_code}')
    data = response.json()
    predictions = data.get('predictions', [])
    print(f'Predictions count: {len(predictions)}')
    if predictions:
        p = predictions[0]
        print(f'Sample: ev={p.get("ev")}, ev_pass={p.get("ev_pass")}')
except Exception as e:
    print(f'Error: {e}')
    import traceback
    traceback.print_exc()
