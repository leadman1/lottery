"""详细检查API返回的所有数据"""
import requests

response = requests.post('http://localhost:8000/api/predictions/predict-all', timeout=120)
print(f'Status: {response.status_code}')
data = response.json()
print(f'Total: {data.get("total")}')
print(f'Skipped: {data.get("skipped")}')
print(f'Kleague: {data.get("kleague_count")}')
print(f'General: {data.get("general_count")}')

predictions = data.get('predictions', [])
print(f'\nPredictions count: {len(predictions)}')
for i, p in enumerate(predictions):
    print(f'\n=== Prediction {i+1} ===')
    print(f'  is_kleague: {p.get("is_kleague")}')
    print(f'  id: {p.get("id")}')
    print(f'  ev: {repr(p.get("ev"))}')
    print(f'  ev_pass: {repr(p.get("ev_pass"))}')
    print(f'  confidence: {p.get("confidence")}')
    # 检查所有key
    print(f'  keys: {list(p.keys())}')
