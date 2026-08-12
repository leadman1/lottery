"""测试预测引擎的EV计算"""
import sys
sys.path.insert(0, '.')

from app.services.prediction_engine import PredictionEngine
from app.database import SessionLocal
from app.models import Match, Odds

db = SessionLocal()

try:
    # 测试一个比赛
    match = db.query(Match).filter(Match.id == 83).first()
    if match:
        print(f"测试比赛: {match.home_team.name if match.home_team else '?'} vs {match.away_team.name if match.away_team else '?'}")
        
        # 创建引擎
        engine = PredictionEngine(league=match.league)
        
        # 预测
        result = engine.predict(match.id, db)
        
        if result:
            print(f"\n预测结果:")
            print(f"  主胜概率: {result.home_win_prob:.2%}")
            print(f"  平局概率: {result.draw_prob:.2%}")
            print(f"  客胜概率: {result.away_win_prob:.2%}")
            print(f"  置信度: {result.confidence:.2%}")
            print(f"  EV: {result.ev if hasattr(result, 'ev') else 'N/A'}")
            print(f"  EV门禁: {result.ev_pass if hasattr(result, 'ev_pass') else 'N/A'}")
            
            # 获取赔率
            odds = db.query(Odds).filter(Odds.match_id == match.id).first()
            if odds:
                print(f"\n赔率:")
                print(f"  主胜: {odds.home_win}")
                print(f"  平局: {odds.draw}")
                print(f"  客胜: {odds.away_win}")
                
                # 手动计算EV
                direction = result.arbitration.get('final_direction', 'home')
                prob = result.home_win_prob if direction == 'home' else result.draw_prob if direction == 'draw' else result.away_win_prob
                odds_val = odds.home_win if direction == 'home' else odds.draw if direction == 'draw' else odds.away_win
                manual_ev = prob * odds_val - 1
                print(f"\n手动计算EV:")
                print(f"  方向: {direction}")
                print(f"  概率: {prob:.2%}")
                print(f"  赔率: {odds_val}")
                print(f"  EV = {prob:.2%} × {odds_val} - 1 = {manual_ev:.2%}")
        else:
            print("预测失败")
    else:
        print("比赛不存在")

finally:
    db.close()
