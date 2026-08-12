"""批量检查预测引擎的EV门禁（使用新参数）"""
import sys
sys.path.insert(0, '.')

from app.services.prediction_engine import PredictionEngine
from app.database import SessionLocal
from app.models import Match, Odds

db = SessionLocal()

try:
    # 获取最近有赔率的比赛
    matches = db.query(Match).join(Odds).filter(
        Match.home_score.isnot(None)  # 有赛果的
    ).order_by(Match.id.desc()).limit(30).all()
    
    print(f"测试 {len(matches)} 场比赛:\n")
    print(f"{'ID':<6} {'比赛':<28} {'概率':<8} {'方向':<8} {'赔率':<8} {'EV':<8} {'置信度':<8} {'通过':<6}")
    print('-' * 90)
    
    pass_count = 0
    total = 0
    
    for match in matches:
        home_name = match.home_team.name if match.home_team else '?'
        away_name = match.away_team.name if match.away_team else '?'
        
        # 获取赔率
        odds = db.query(Odds).filter(Odds.match_id == match.id).first()
        if not odds:
            continue
        
        # 创建引擎并预测
        engine = PredictionEngine(league=match.league)
        result = engine.predict(match.id, db)
        
        if result:
            arbitration = result.arbitration if hasattr(result, 'arbitration') and result.arbitration else {}
            direction = arbitration.get('final_direction', 'home')
            
            # 获取该方向的概率和赔率
            if direction == 'home':
                prob = result.home_win_prob
                odds_val = odds.home_win
            elif direction == 'draw':
                prob = result.draw_prob
                odds_val = odds.draw
            else:
                prob = result.away_win_prob
                odds_val = odds.away_win
            
            if prob and odds_val:
                ev = prob * odds_val - 1
                conf = result.confidence
                
                # 使用新门禁参数
                min_conf = engine.params.min_confidence_threshold if hasattr(engine.params, 'min_confidence_threshold') else 0.40
                min_ev = engine.params.min_ev_threshold if hasattr(engine.params, 'min_ev_threshold') else 0.0
                max_ev = engine.params.max_ev_threshold if hasattr(engine.params, 'max_ev_threshold') else 0.25
                
                ev_pass = (conf >= min_conf and ev > min_ev and ev < max_ev)
                
                if ev_pass:
                    pass_count += 1
                total += 1
                
                direction_cn = {'home': '主胜', 'draw': '平局', 'away': '客胜'}.get(direction, direction)
                match_name = f'{home_name[:10]} vs {away_name[:10]}'
                print(f'{match.id:<6} {match_name:<28} {prob:<8.1%} {direction_cn:<8} {odds_val:<8.2f} {ev:<8.1%} {conf:<8.1%} {"Y" if ev_pass else "N":<6}')
    
    print(f'\n通过EV门禁(置信度>={min_conf:.0%}, 0<EV<{max_ev:.0%}): {pass_count}/{total} ({pass_count/max(total,1)*100:.1f}%)')
    
finally:
    db.close()
