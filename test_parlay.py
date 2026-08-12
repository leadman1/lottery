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

# 检查第一条预测的 value_bet 和 cold_surprise 格式
if predictions:
    p = predictions[0]
    print('value_bet 类型: {}, 值: {}'.format(type(p.get('value_bet')).__name__, p.get('value_bet')))
    print('cold_surprise 类型: {}, 值: {}'.format(type(p.get('cold_surprise')).__name__, p.get('cold_surprise')))

# 生成组单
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

body = json.dumps({'config': config, 'predictions': predictions}, ensure_ascii=False).encode()
req2 = urllib.request.Request(
    'http://localhost:8000/api/parlay/generate',
    data=body,
    headers={'Content-Type': 'application/json'},
    method='POST'
)

try:
    with urllib.request.urlopen(req2, timeout=30) as r:
        result = json.loads(r.read())
    print('候选比赛数: {}'.format(result['candidates_count']))
    print('组合数: {}'.format(result['combos_count']))
    if result['combos']:
        print('第一个组合赔率: {:.2f}'.format(result['combos'][0]['total_odds']))
except urllib.error.HTTPError as e:
    body = e.read().decode('utf-8', errors='replace')
    print('HTTP错误 {}: {}'.format(e.code, body[:1000]))
except Exception as e:
    print('错误: {}: {}'.format(type(e).__name__, e))
    import traceback
    traceback.print_exc()
