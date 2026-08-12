# -*- coding: utf-8 -*-
import urllib.request, json

# 模拟前端发送的请求
config = {
    'min_confidence': 0.35,
    'min_prob_diff': 0,
    'min_value_deviation': 0.02,
    'min_cold_surprise_rate': 0.15,
    'leagues': [],
    'exclude_leagues': [],
    'odds_min': 1.2,
    'odds_max': 15,
    'min_parlay_count': 2,
    'max_parlay_count': 5,
    'prefer_value_bets': True,
    'prefer_cold_surprises': False,
    'exclude_same_league': False,
    'exclude_same_time': True,
    'sort_by': 'confidence'
}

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

# 检查每条预测的字段
for i, p in enumerate(predictions):
    print('\n预测 {}:'.format(i))
    print('  value_bet 类型: {}'.format(type(p.get('value_bet'))))
    print('  cold_surprise 类型: {}'.format(type(p.get('cold_surprise'))))

# 构建请求体
body = {
    'config': config,
    'predictions': predictions
}

body_json = json.dumps(body, ensure_ascii=False).encode()
print('\n请求体大小: {} bytes'.format(len(body_json)))

# 发送请求
req2 = urllib.request.Request(
    'http://localhost:8000/api/parlay/generate',
    data=body_json,
    headers={'Content-Type': 'application/json'},
    method='POST'
)

try:
    with urllib.request.urlopen(req2, timeout=30) as r:
        result = json.loads(r.read())
    print('\n成功!')
    print('候选比赛数: {}'.format(result['candidates_count']))
    print('组合数: {}'.format(result['combos_count']))
except urllib.error.HTTPError as e:
    body = e.read().decode('utf-8', errors='replace')
    print('\nHTTP错误 {}: {}'.format(e.code, body[:2000]))
except Exception as e:
    print('\n错误: {}: {}'.format(type(e).__name__, e))
