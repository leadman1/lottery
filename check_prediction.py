# -*- coding: utf-8 -*-
import urllib.request, json

# 获取预测
req = urllib.request.Request(
    'http://localhost:8000/api/predictions/predict-all',
    data=b'{}',
    headers={'Content-Type': 'application/json'},
    method='POST'
)
with urllib.request.urlopen(req, timeout=15) as r:
    predictions = json.loads(r.read())['predictions']

print('获取到 {} 条预测'.format(len(predictions)))

# 检查第一条的字段
p = predictions[0]
print('\n第一条预测的字段:')
for k in sorted(p.keys()):
    v = p[k]
    if k == 'odds':
        print('  {}: {{...}}'.format(k))
    elif isinstance(v, dict):
        print('  {}: {{...}}'.format(k))
    else:
        print('  {}: {}'.format(k, v))
