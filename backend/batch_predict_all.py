import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from sqlalchemy import text
from app.database import SessionLocal
from app.models.team import Match, MatchStatus
from app.models.prediction import Prediction
from app.services.prediction_engine import PredictionEngine, MODEL_VERSION

def clean_and_predict_all():
    db = SessionLocal()
    
    try:
        # 1. 先清理重复的预测记录，每场比赛只保留1条
        print("=== Cleaning duplicate predictions ===")
        db.execute(text("""
            DELETE FROM predictions 
            WHERE id NOT IN (
                SELECT MIN(id) 
                FROM predictions 
                GROUP BY match_id
            )
        """))
        db.commit()
        
        # 获取清理后的统计
        remaining = db.query(Prediction).count()
        unique_matches = db.query(Prediction.match_id).distinct().count()
        print(f"After cleanup: {remaining} predictions for {unique_matches} matches")
        
        # 2. 获取所有已结束且有比分、没有预测记录的比赛
        print("\n=== Generating predictions for finished matches ===")
        
        # 先获取所有已结束的比赛
        finished_matches = db.query(Match).filter(
            Match.status == MatchStatus.FINISHED,
            Match.home_score.isnot(None)
        ).all()
        
        print(f"Found {len(finished_matches)} finished matches")
        
        stats = {"total": 0, "predicted": 0, "skipped": 0, "errors": 0}
        
        for match in finished_matches:
            stats["total"] += 1
            
            # 检查是否已有预测
            existing = db.query(Prediction).filter(
                Prediction.match_id == match.id
            ).first()
            
            if existing:
                stats["skipped"] += 1
                continue
            
            try:
                # 生成预测
                engine = PredictionEngine(league=match.league)
                result = engine.predict(match.id, db, league=match.league)
                
                if not result:
                    stats["skipped"] += 1
                    continue
                
                # 计算预测方向
                probs = {
                    'home_win': result.home_win_prob,
                    'draw': result.draw_prob,
                    'away_win': result.away_win_prob,
                }
                predicted_direction = max(probs, key=probs.get)
                
                # 计算是否正确
                home_score = match.home_score or 0
                away_score = match.away_score or 0
                if home_score > away_score:
                    actual_result = "home_win"
                elif home_score < away_score:
                    actual_result = "away_win"
                else:
                    actual_result = "draw"
                is_correct = (predicted_direction == actual_result)
                
                # 保存预测记录
                prediction = Prediction(
                    match_id=match.id,
                    model_version=MODEL_VERSION,
                    home_win_prob=result.home_win_prob,
                    draw_prob=result.draw_prob,
                    away_win_prob=result.away_win_prob,
                    predicted_home_score=result.predicted_home_score,
                    predicted_away_score=result.predicted_away_score,
                    over_2_5_prob=result.over_2_5_prob,
                    confidence=result.confidence,
                    recommendation=result.recommendation,
                    predicted_direction=predicted_direction,
                    is_correct=is_correct,
                    ev=getattr(result, 'ev', 0) or 0,
                    ev_pass=getattr(result, 'ev_pass', False) or False,
                )
                db.add(prediction)
                db.commit()
                
                home_name = match.home_team.name if match.home_team else "Unknown"
                away_name = match.away_team.name if match.away_team else "Unknown"
                print(f"  Match {match.id}: {home_name} vs {away_name} ({home_score}-{away_score}), "
                      f"Pred: {predicted_direction}, Correct: {is_correct}")
                stats["predicted"] += 1
                
            except Exception as e:
                print(f"  Match {match.id}: error - {e}")
                stats["errors"] += 1
                db.rollback()
        
        print(f"\n=== Summary ===")
        print(f"Total finished matches: {stats['total']}")
        print(f"New predictions: {stats['predicted']}")
        print(f"Already had prediction: {stats['skipped']}")
        print(f"Errors: {stats['errors']}")
        
        # 3. 最终统计
        print("\n=== Final Statistics ===")
        total_preds = db.query(Prediction).count()
        correct_preds = db.query(Prediction).filter(Prediction.is_correct == True).count()
        total_with_correct = db.query(Prediction).filter(Prediction.is_correct.isnot(None)).count()
        
        print(f"Total predictions: {total_preds}")
        print(f"With accuracy marked: {total_with_correct}")
        print(f"Correct: {correct_preds}")
        if total_with_correct > 0:
            print(f"Overall accuracy: {correct_preds/total_with_correct*100:.1f}%")
        
    finally:
        db.close()

if __name__ == "__main__":
    clean_and_predict_all()
