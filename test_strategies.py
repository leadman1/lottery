import requests
import json

print("=== 测试策略化回测框架 ===\n")

# 测试1: 获取策略列表
print("--- 测试1: 策略列表 ---")
r = requests.get('http://localhost:8000/api/backtest/strategies')
if r.status_code == 200:
    for s in r.json()['strategies']:
        print(f"  {s['name']}: {s['display_name']} - {s['description']}")
else:
    print(f"错误: {r.status_code} {r.text[:300]}")

base_data = {
    'league': 'K联赛',
    'start_date': '2024-01-01',
    'end_date': '2024-12-31',
    'weight_elo': 0.30,
    'weight_market': 0.45,
    'weight_poisson': 0.25,
    'confidence_threshold': 0.45,
    'enable_confidence_filter': False,
    'min_ev': 0.03,
    'enable_value_filter': False,
    'odds_min': 1.5,
    'odds_max': 5.0,
    'enable_odds_filter': False,
    'stake_amount': 100
}

# 测试2: 胜平负策略
print("\n--- 测试2: 胜平负策略 ---")
data = dict(base_data)
data['strategy'] = 'win_draw_win'
r = requests.post('http://localhost:8000/api/backtest/run', json=data, timeout=60)
if r.status_code == 200:
    result = r.json()
    s = result['summary']
    print(f"  策略: {result.get('strategy_name')}")
    print(f"  投注: {s['traded_matches']}, 胜率: {s['win_rate']*100:.1f}%")
    print(f"  策略统计: {json.dumps(result.get('strategy_summary', {}), ensure_ascii=False)}")
else:
    print(f"  错误: {r.status_code} {r.text[:300]}")

# 测试3: 冷门策略
print("\n--- 测试3: 冷门策略 ---")
data = dict(base_data)
data['strategy'] = 'cold_surprise'
data['min_cold_score'] = 5.0
r = requests.post('http://localhost:8000/api/backtest/run', json=data, timeout=60)
if r.status_code == 200:
    result = r.json()
    s = result['summary']
    print(f"  策略: {result.get('strategy_name')}")
    print(f"  投注: {s['traded_matches']}, 胜率: {s['win_rate']*100:.1f}%")
    print(f"  策略统计: {json.dumps(result.get('strategy_summary', {}), ensure_ascii=False)}")
    if result['trades']:
        t = result['trades'][0]
        print(f"  示例: {t['home_team']} vs {t['away_team']} 方向={t['direction']} 原因={t.get('strategy_reason')}")
else:
    print(f"  错误: {r.status_code} {r.text[:300]}")

# 测试4: 价值投注策略
print("\n--- 测试4: 价值投注策略 ---")
data = dict(base_data)
data['strategy'] = 'value_bet'
r = requests.post('http://localhost:8000/api/backtest/run', json=data, timeout=60)
if r.status_code == 200:
    result = r.json()
    s = result['summary']
    print(f"  策略: {result.get('strategy_name')}")
    print(f"  投注: {s['traded_matches']}, 胜率: {s['win_rate']*100:.1f}%")
    print(f"  策略统计: {json.dumps(result.get('strategy_summary', {}), ensure_ascii=False)}")
    if result['trades']:
        t = result['trades'][0]
        print(f"  示例: {t['home_team']} vs {t['away_team']} 方向={t['direction']} 原因={t.get('strategy_reason')}")
else:
    print(f"  错误: {r.status_code} {r.text[:300]}")

# 测试5: 强冷门策略
print("\n--- 测试5: 强冷门策略 ---")
data = dict(base_data)
data['strategy'] = 'cold_surprise'
data['require_strong_cold'] = True
r = requests.post('http://localhost:8000/api/backtest/run', json=data, timeout=60)
if r.status_code == 200:
    result = r.json()
    s = result['summary']
    print(f"  策略: {result.get('strategy_name')}")
    print(f"  投注: {s['traded_matches']}, 胜率: {s['win_rate']*100:.1f}%")
else:
    print(f"  错误: {r.status_code} {r.text[:300]}")

print("\n=== 测试完成 ===")
