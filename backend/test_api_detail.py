"""详细检查API返回数据"""
import requests
import json

response = requests.post('http://localhost:8000/api/predictions/predict-all', timeout=120)
print(f'Status: {response.status_code}')
data = response.json()
predictions = data.get('predictions', [])
print(f'Predictions count: {len(predictions)}')
for i, p in enumerate(predictions):
    print(f'\n=== Prediction {i+1} ===')
    print(f'  id: {p.get("id")}')
    print(f'  ev: {p.get("ev")}')
    print(f'  ev_pass: {p.get("ev_pass")}')
    print(f'  confidence: {p.get("confidence")}')
    print(f'  recommendation: {p.get("recommendation")}')
