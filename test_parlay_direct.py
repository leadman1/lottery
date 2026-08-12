# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, r'e:\AI编程\彩票系统V1.0（qoder）\backend')

from app.services.auto_parlay import AutoParlayService

# 模拟预测数据（对象格式）
predictions = [
    {
        "match_id": 96,
        "league": "挪超",
        "home_team": "球队A",
        "away_team": "球队B",
        "match_time": "2026-08-07T07:00:00",
        "confidence": 0.32,
        "home_win_prob": 0.341,
        "draw_prob": 0.273,
        "away_win_prob": 0.386,
        "value_bet": None,  # 对象格式
        "cold_surprise": None,
        "trap_alert": None,
        "odds": {"home_win": 2.1, "draw": 3.2, "away_win": 2.95}
    },
    {
        "match_id": 97,
        "league": "挪超",
        "home_team": "球队C",
        "away_team": "球队D",
        "match_time": "2026-08-06T23:00:00",
        "confidence": 0.59,
        "home_win_prob": 0.279,
        "draw_prob": 0.269,
        "away_win_prob": 0.452,
        "value_bet": {"has_value": False, "best_direction": None, "directions": {}},
        "cold_surprise": None,
        "trap_alert": None,
        "odds": {"home_win": 2.65, "draw": 3.15, "away_win": 2.3}
    },
    {
        "match_id": 98,
        "league": "挪超",
        "home_team": "球队E",
        "away_team": "球队F",
        "match_time": "2026-08-07T00:00:00",
        "confidence": 0.59,
        "home_win_prob": 0.295,
        "draw_prob": 0.268,
        "away_win_prob": 0.437,
        "value_bet": {"has_value": False, "best_direction": None, "directions": {}},
        "cold_surprise": None,
        "trap_alert": None,
        "odds": {"home_win": 2.65, "draw": 3.15, "away_win": 2.3}
    },
    {
        "match_id": 99,
        "league": "挪超",
        "home_team": "球队G",
        "away_team": "球队H",
        "match_time": "2026-08-07T01:45:00",
        "confidence": 0.42,
        "home_win_prob": 0.418,
        "draw_prob": 0.249,
        "away_win_prob": 0.333,
        "value_bet": {"has_value": False, "best_direction": None, "directions": {}},
        "cold_surprise": None,
        "trap_alert": None,
        "odds": {"home_win": 1.48, "draw": 3.8, "away_win": 5.3}
    },
    {
        "match_id": 100,
        "league": "挪超",
        "home_team": "球队I",
        "away_team": "球队J",
        "match_time": "2026-08-07T03:00:00",
        "confidence": 0.66,
        "home_win_prob": 0.462,
        "draw_prob": 0.305,
        "away_win_prob": 0.233,
        "value_bet": None,
        "cold_surprise": None,
        "trap_alert": None,
        "odds": {"home_win": 1.65, "draw": 3.5, "away_win": 4.5}
    },
]

# 生成组单
service = AutoParlayService()
try:
    result = service.process_predictions(predictions)
    print('候选比赛数: {}'.format(result['candidates_count']))
    print('组合数: {}'.format(result['combos_count']))
    if result['combos']:
        print('第一个组合赔率: {:.2f}'.format(result['combos'][0]['total_odds']))
        print('第一个组合类型: {}'.format(result['combos'][0]['combo_type']))
except Exception as e:
    print('错误: {}: {}'.format(type(e).__name__, e))
    import traceback
    traceback.print_exc()
