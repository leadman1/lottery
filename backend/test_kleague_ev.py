"""测试K联赛EV计算"""
import sys
sys.path.insert(0, '.')

from app.services.kleague.kleague_predictor import KLeaguePredictor

# 测试K联赛预测器
predictor = KLeaguePredictor('kor')

# 模拟比赛数据
match_data = {
    'match_id': 123,
    'home_team': 'Home Team',
    'away_team': 'Away Team',
    'match_date': '2026-08-12',
    'league': 'kor',
}

result = predictor.predict_full_match(match_data)
print(f"K联赛结果包含的key: {list(result.keys())}")
print(f"ev字段存在: {'ev' in result}")
print(f"confidence_score: {result.get('confidence_score')}")

# 测试获取ev
ev = result.get('ev', 0) or 0
print(f"计算后的ev: {ev}")
