"""
Prediction API Router
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from typing import List
from sqlalchemy import case

from app.database import get_db
from app.models.team import Match, MatchStatus
from app.models.prediction import Prediction, PredictionAccuracy
from app.models.odds import Odds, MatchFeature, HeadToHead, RecentForm, PredictionAnalysis
from app.services.prediction_engine import PredictionEngine, MODEL_VERSION
from app.services.kleague.kleague_predictor import KLeaguePredictor
from app.services.kleague.league_params import get_league_params

router = APIRouter(prefix="/predictions", tags=["预测分析"])

# v2.0: 引擎不再全局实例化，改为按需创建（支持联赛参数）
# engine = PredictionEngine()


def calculate_discovery(home_win_prob, draw_prob, away_win_prob, odds):
    """计算价值发现：模型概率与赔率隐含概率的偏差
    偏差 = 模型概率 - 赔率隐含概率(1/赔率)
    偏差 > 5% 标记为'发现'（价值投注机会）
    """
    if not odds:
        return {
            "is_discovery": False,
            "discovery_direction": None,
            "discovery_ev": None,
        }
    
    # 计算三个方向的偏差：模型概率 - 赔率隐含概率
    dev_home = (home_win_prob - 1.0 / odds.home_win) if odds.home_win else 0
    dev_away = (away_win_prob - 1.0 / odds.away_win) if odds.away_win else 0
    dev_draw = (draw_prob - 1.0 / odds.draw) if odds.draw else 0
    
    # 找出偏差最大的方向（发现方向）
    devs = {"home_win": dev_home, "away_win": dev_away, "draw": dev_draw}
    discovery_direction = max(devs, key=devs.get)
    discovery_dev = devs[discovery_direction]
    is_discovery = discovery_dev > 0.05  # 偏差 > 5% 标记为发现
    
    return {
        "is_discovery": is_discovery,
        "discovery_direction": discovery_direction if is_discovery else None,
        "discovery_ev": discovery_dev if is_discovery else None,  # 实际存储的是偏差值
    }


def _save_prediction_analysis(db, match, result):
    """
    保存完整的预测分析记录到 prediction_analysis 表
    """
    import json
    from datetime import datetime
    
    try:
        # 检查是否已有记录
        existing = db.query(PredictionAnalysis).filter(
            PredictionAnalysis.match_id == match.id
        ).first()
        
        # 获取因子数据
        factors = result.factors if hasattr(result, 'factors') else None
        odds_data = result.odds if hasattr(result, 'odds') else {}
        
        # 因子概率
        elo_prob = factors.elo_prob if factors else {}
        odds_prob = getattr(factors, 'market_prob', {}) if factors else {}
        form_prob = getattr(factors, 'form_prob', {}) if factors else {}
        h2h_prob = factors.h2h_prob if factors else {}
        injury_adj = factors.injury_adj if factors else {}
        factor_weights = factors.weights if factors and hasattr(factors, 'weights') else {}
        
        # 推荐级别
        rec = result.recommendation if result.recommendation else ""
        rec_level = "watch"
        if "强烈推荐" in rec:
            rec_level = "strong"
        elif "推荐" in rec:
            rec_level = "recommend"
        elif "谨慎" in rec:
            rec_level = "cautious"
        
        # 获取近况和交锋数据
        home_form = db.query(RecentForm).filter(
            RecentForm.match_id == match.id,
            RecentForm.team_side == "home"
        ).limit(5).all()
        away_form = db.query(RecentForm).filter(
            RecentForm.match_id == match.id,
            RecentForm.team_side == "away"
        ).limit(5).all()
        h2h_records = db.query(HeadToHead).filter(
            HeadToHead.match_id == match.id
        ).limit(10).all()
        
        form_home_list = [{"date": r.match_date, "score": r.full_score, "result": r.result} for r in home_form] if home_form else []
        form_away_list = [{"date": r.match_date, "score": r.full_score, "result": r.result} for r in away_form] if away_form else []
        h2h_list = [{"date": r.match_date, "home": r.home_team, "away": r.away_team, "score": r.full_score, "result": r.result} for r in h2h_records] if h2h_records else []
        
        # 计算因子一致性
        directions = []
        # 基于各因子概率确定方向
        if result.home_win_prob > result.draw_prob and result.home_win_prob > result.away_win_prob:
            directions.append("home")
        if result.draw_prob > result.home_win_prob and result.draw_prob > result.away_win_prob:
            directions.append("draw")
        if result.away_win_prob > result.home_win_prob and result.away_win_prob > result.draw_prob:
            directions.append("away")
        # 因子一致性: 1表示完全一致(单方向), 0.5表示多方向混合
        agreement = 1.0 if len(directions) == 1 else (0.5 if len(directions) > 1 else 0.33)
        
        # 获取赔率
        odds = db.query(Odds).filter(Odds.match_id == match.id).first()
        
        if existing:
            # 更新
            existing.final_prob_home = result.home_win_prob
            existing.final_prob_draw = result.draw_prob
            existing.final_prob_away = result.away_win_prob
            existing.confidence = result.confidence
            existing.prob_diff = result.prob_diff if hasattr(result, 'prob_diff') else 0
            existing.factor_agreement = agreement
            existing.confidence_pass = 1 if result.confidence_pass else 0
            existing.recommendation = result.recommendation
            existing.recommendation_level = rec_level
            existing.predicted_score = f"{int(result.predicted_home_score or 0)}:{int(result.predicted_away_score or 0)}"
            existing.predicted_home_goals = result.predicted_home_score
            existing.predicted_away_goals = result.predicted_away_score
            existing.over_2_5_prob = result.over_2_5_prob
            existing.analysis_updated_at = datetime.now()
            
            # 价值发现
            if hasattr(result, 'value_bet') and result.value_bet:
                existing.is_discovery = 1
                existing.discovery_direction = result.value_bet.get('direction')
                existing.discovery_deviation = result.value_bet.get('deviation')
                existing.discovery_odds = result.value_bet.get('odds')
                existing.discovery_prob = result.value_bet.get('prob')
        else:
            # 新建
            analysis = PredictionAnalysis(
                match_id=match.id,
                model_version=getattr(result, 'league_params', MODEL_VERSION) or MODEL_VERSION,
                league_code=getattr(result, 'league_params', ''),
                home_team=match.home_team.name if match.home_team else "",
                away_team=match.away_team.name if match.away_team else "",
                
                # ELO
                elo_home=match.home_team.elo_rating if match.home_team else 1500,
                elo_away=match.away_team.elo_rating if match.away_team else 1500,
                elo_prob_home=elo_prob.get('home', 0),
                elo_prob_draw=elo_prob.get('draw', 0),
                elo_prob_away=elo_prob.get('away', 0),
                
                # 赔率
                odds_home=odds.home_win if odds else None,
                odds_draw=odds.draw if odds else None,
                odds_away=odds.away_win if odds else None,
                odds_prob_home=1/odds.home_win if odds and odds.home_win else 0,
                odds_prob_draw=1/odds.draw if odds and odds.draw else 0,
                odds_prob_away=1/odds.away_win if odds and odds.away_win else 0,
                
                # 近况
                form_home_records=json.dumps(form_home_list),
                form_away_records=json.dumps(form_away_list),
                form_prob_home=form_prob.get('home', 0),
                form_prob_draw=form_prob.get('draw', 0),
                form_prob_away=form_prob.get('away', 0),
                
                # 交锋
                h2h_records=json.dumps(h2h_list),
                h2h_prob_home=h2h_prob.get('home', 0),
                h2h_prob_draw=h2h_prob.get('draw', 0),
                h2h_prob_away=h2h_prob.get('away', 0),
                
                # 伤停
                injury_home_penalty=injury_adj.get('home_penalty', 0),
                injury_away_penalty=injury_adj.get('away_penalty', 0),
                
                # 因子权重
                weight_elo=factor_weights.get('elo', 0.25),
                weight_odds=factor_weights.get('odds', 0.20),
                weight_form=factor_weights.get('form', 0.30),
                weight_h2h=factor_weights.get('h2h', 0.10),
                weight_injury=factor_weights.get('injury', 0.10),
                weight_league=factor_weights.get('league', 0.05),
                
                # 最终结果
                final_prob_home=result.home_win_prob,
                final_prob_draw=result.draw_prob,
                final_prob_away=result.away_win_prob,
                
                # 置信度
                confidence=result.confidence,
                prob_diff=result.prob_diff if hasattr(result, 'prob_diff') else 0,
                factor_agreement=agreement,
                confidence_pass=1 if result.confidence_pass else 0,
                
                # 推荐
                recommendation=result.recommendation,
                recommendation_level=rec_level,
                
                # 比分
                predicted_score=f"{int(result.predicted_home_score or 0)}:{int(result.predicted_away_score or 0)}",
                predicted_home_goals=result.predicted_home_score,
                predicted_away_goals=result.predicted_away_score,
                over_2_5_prob=result.over_2_5_prob,
                
                # 赛果
                actual_score_home=match.home_score,
                actual_score_away=match.away_score,
                analysis_updated_at=datetime.now(),
            )
            db.add(analysis)
        
        db.commit()
        
    except Exception as e:
        db.rollback()
        import logging
        logging.getLogger(__name__).error(f"保存分析记录失败: {e}")
        raise

# K联赛标识关键词（用于K联赛专用六维分析模型）
K_LEAGUE_KEYWORDS = ["K1", "K2", "K LEAGUE", "韩K", "K联赛"]

# 韩职联赛（使用通用多因子模型）
HANZHI_KEYWORDS = ["韩职"]


def is_kleague_match(league: str) -> bool:
    """判断是否为K联赛比赛"""
    if not league:
        return False
    league_upper = league.upper()
    return any(keyword in league_upper for keyword in K_LEAGUE_KEYWORDS)


def get_league_code(league: str) -> str:
    """从联赛名称获取联赛代码"""
    if not league:
        return "DEFAULT"
    league_upper = league.upper()
    if "K2" in league_upper or "K LEAGUE 2" in league_upper:
        return "K2"
    if "K1" in league_upper or "K LEAGUE 1" in league_upper or "韩K" in league or "韩职" in league:
        return "K1"
    return "DEFAULT"


@router.post("/predict/{match_id}")
def predict_match(match_id: int, db: Session = Depends(get_db)):
    """对指定比赛进行多因子预测（自动识别K联赛并使用专用预测器）"""
    # 获取比赛信息
    match = db.query(Match).options(
        joinedload(Match.home_team), joinedload(Match.away_team)
    ).filter(Match.id == match_id).first()
    
    if not match:
        raise HTTPException(status_code=404, detail="比赛不存在")
    
    # 防重复：检查是否已有预测记录
    existing = db.query(Prediction).filter(
        Prediction.match_id == match_id
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="该比赛已有预测记录，不能重复预测")
    
    # 判断是否为K联赛比赛
    if is_kleague_match(match.league):
        # 使用K联赛专用预测器
        league_code = get_league_code(match.league)
        kleague_predictor = KLeaguePredictor(league_code)
        
        # 准备比赛数据
        match_data = {
            'match_id': match.id,
            'home_team': match.home_team.name if match.home_team else "未知",
            'away_team': match.away_team.name if match.away_team else "未知",
            'match_date': match.match_time.strftime('%Y-%m-%d') if match.match_time else '',
            'league': league_code,
        }
        
        # 获取赔率数据（如果有）
        odds_data = None
        from app.models.odds import Odds
        odds = db.query(Odds).filter(Odds.match_id == match_id).first()
        if odds:
            odds_data = {
                'home_odds': odds.home_win,
                'draw_odds': odds.draw,
                'away_odds': odds.away_win,
            }
        
        # 执行K联赛预测
        kleague_result = kleague_predictor.predict_full_match(match_data, odds_data)
        
        # 计算预测方向（取概率最大者）
        probs = {
            'home_win': kleague_result['predictions']['direction']['home_win_prob'],
            'draw': kleague_result['predictions']['direction']['draw_prob'],
            'away_win': kleague_result['predictions']['direction']['away_win_prob'],
        }
        predicted_direction = max(probs, key=probs.get)
        
        # 保存到数据库（使用通用格式）
        prediction = Prediction(
            match_id=match_id,
            model_version=f"kleague_{league_code}",
            home_win_prob=kleague_result['predictions']['direction']['home_win_prob'],
            draw_prob=kleague_result['predictions']['direction']['draw_prob'],
            away_win_prob=kleague_result['predictions']['direction']['away_win_prob'],
            predicted_home_score=kleague_result['predictions']['score']['expected_home_goals'],
            predicted_away_score=kleague_result['predictions']['score']['expected_away_goals'],
            over_2_5_prob=kleague_result['predictions']['over_under']['over_prob'],
            confidence=kleague_result['confidence_score'] / 100,
            ev=kleague_result.get('ev', 0) or 0,
            ev_pass=kleague_result.get('ev_pass', False) or False,
            recommendation=kleague_result['final_recommendation']['summary'],
            predicted_direction=predicted_direction,
        )
        db.add(prediction)
        db.commit()
        
        # 返回K联赛专用结果
        return {
            "match": {
                "id": match.id,
                "league": match.league,
                "home_team": match.home_team.name if match.home_team else "未知",
                "away_team": match.away_team.name if match.away_team else "未知",
                "match_time": match.match_time.isoformat() if match.match_time else None,
            },
            "is_kleague": True,
            "league_code": league_code,
            "kleague_prediction": kleague_result,
            "model_version": f"kleague_{league_code}",
        }
    else:
        # 使用通用预测器（v2.0: 创建带联赛参数的引擎）
        engine = PredictionEngine(league=match.league)
        result = engine.predict(match_id, db, league=match.league)
        if not result:
            raise HTTPException(status_code=404, detail="数据不足，无法预测")

        # 计算预测方向（取概率最大者）
        probs = {
            'home_win': result.home_win_prob,
            'draw': result.draw_prob,
            'away_win': result.away_win_prob,
        }
        predicted_direction = max(probs, key=probs.get)

        # 保存到数据库
        prediction = Prediction(
            match_id=match_id,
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
            ev=getattr(result, 'ev', 0) or 0,
            ev_pass=getattr(result, 'ev_pass', False) or False,
        )
        db.add(prediction)
        db.commit()

        # 同时保存完整分析记录到 prediction_analysis 表
        try:
            _save_prediction_analysis(db, match, result)
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"保存分析记录失败: {e}")

        # 获取引擎参数
        engine_params = engine.params
        
        return {
            "match": {
                "id": match.id,
                "league": match.league,
                "home_team": match.home_team.name if match.home_team else "未知",
                "away_team": match.away_team.name if match.away_team else "未知",
                "match_time": match.match_time.isoformat() if match.match_time else None,
            },
            "is_kleague": False,
            "prediction": {
                "home_win_prob": result.home_win_prob,
                "draw_prob": result.draw_prob,
                "away_win_prob": result.away_win_prob,
                "predicted_home_score": result.predicted_home_score,
                "predicted_away_score": result.predicted_away_score,
                "over_2_5_prob": result.over_2_5_prob,
                "confidence": result.confidence,
                "recommendation": result.recommendation,
                "value_bet": result.value_bet,
                "cold_surprise": getattr(result, 'cold_surprise', None),
                "trap_alert": getattr(result, 'trap_alert', None),
            },
            "factors": {
                "elo": result.factors.elo_prob,
                "market": result.factors.market_prob,
                "form": result.factors.form_prob,
                "h2h": result.factors.h2h_prob,
                "injury": result.factors.injury_adj,
                "weights": result.factors.three_source_weights,
            },
            # v3.0 新增字段
            "three_source": {
                "prob": getattr(result, 'three_source_prob', {}),
                "weights": {
                    "elo": engine_params.weight_elo,
                    "market": engine_params.weight_market,
                    "poisson": engine_params.weight_poisson,
                },
            },
            "adjustment_details": getattr(result, 'adjustment_details', {}),
            "arbitration": getattr(result, 'arbitration', {}),
            "multi_model": getattr(result, 'multi_model', {}),
            "league_params": getattr(result, 'league_params', ''),
            "poisson_available": getattr(result, 'poisson_available', True),
            "model_version": MODEL_VERSION,
        }


@router.post("/predict-all")
def predict_all_matches(db: Session = Depends(get_db)):
    """对所有未开始的比赛批量预测（自动识别K联赛）"""
    # 竞彩正确顺序：周六 → 周日 → 周一 → 周二 → 周三 → 周四 → 周五
    # 使用SQLAlchemy case创建自定义排序
    day_order = case(
        (Match.match_num.like('周六%'), 1),
        (Match.match_num.like('周日%'), 2),
        (Match.match_num.like('周一%'), 3),
        (Match.match_num.like('周二%'), 4),
        (Match.match_num.like('周三%'), 5),
        (Match.match_num.like('周四%'), 6),
        (Match.match_num.like('周五%'), 7),
        else_=8
    )
    
    # 按竞彩编号正确顺序排序，无编号的放最后按时间排序
    matches = db.query(Match).filter(
        Match.status == "scheduled"
    ).order_by(
        day_order,
        Match.match_num.asc().nullslast(),
        Match.match_time.asc()
    ).all()
    results = []
    kleague_count = 0
    general_count = 0
    skipped_count = 0

    for match in matches:
        # 获取比赛详细信息
        m = db.query(Match).options(
            joinedload(Match.home_team), joinedload(Match.away_team)
        ).filter(Match.id == match.id).first()
        
        # 防重复：检查是否已有预测记录，如果有则直接返回现有预测
        existing = db.query(Prediction).filter(
            Prediction.match_id == match.id
        ).first()
        if existing:
            skipped_count += 1
            # 获取赔率
            odds = db.query(Odds).filter(Odds.match_id == match.id).first()
            odds_info = None
            if odds:
                odds_info = {
                    "home_win": odds.home_win,
                    "draw": odds.draw,
                    "away_win": odds.away_win,
                    "handicap_home_win": odds.handicap_home,
                    "handicap_draw": odds.handicap_draw,
                    "handicap_away_win": odds.handicap_away,
                    "handicap": odds.handicap,
                }
            
            # 计算EV发现
            home_prob = existing.home_win_prob or 0
            draw_prob = existing.draw_prob or 0
            away_prob = existing.away_win_prob or 0
            discovery_info = calculate_discovery(home_prob, draw_prob, away_prob, odds)
            
            # 如果数据库中discovery字段为空，将实时计算结果回写保存
            if existing.is_discovery is None and discovery_info['is_discovery']:
                existing.is_discovery = discovery_info['is_discovery']
                existing.discovery_direction = discovery_info['discovery_direction']
                existing.discovery_ev = discovery_info['discovery_ev']
                # 如果比赛已有结果，同时计算discovery_correct
                if match.status == MatchStatus.FINISHED and match.home_score is not None:
                    if match.home_score > match.away_score:
                        actual = 'home_win'
                    elif match.home_score < match.away_score:
                        actual = 'away_win'
                    else:
                        actual = 'draw'
                    existing.discovery_correct = (discovery_info['discovery_direction'] == actual)
                db.commit()
            elif existing.is_discovery is None and not discovery_info['is_discovery']:
                # 没有发现也标记为False（区分"未计算"和"无发现"）
                existing.is_discovery = False
                db.commit()
            
            # 生成value_bet描述
            value_bet = None
            if discovery_info['is_discovery']:
                direction_map = {"home_win": "主胜", "draw": "平局", "away_win": "客胜"}
                dir_text = direction_map.get(discovery_info['discovery_direction'], '')
                value_bet = f"{dir_text} 偏差=+{discovery_info['discovery_ev']*100:.1f}%"
            
            results.append({
                "match_id": match.id,
                "league": match.league,
                "period": match.period or "",
                "match_num": match.match_num or "",
                "is_kleague": is_kleague_match(match.league),
                "home_team": m.home_team.name if m.home_team else "未知",
                "away_team": m.away_team.name if m.away_team else "未知",
                "match_time": match.match_time.isoformat() if match.match_time else None,
                "home_win_prob": existing.home_win_prob,
                "draw_prob": existing.draw_prob,
                "away_win_prob": existing.away_win_prob,
                "predicted_score": f"{existing.predicted_home_score:.1f} - {existing.predicted_away_score:.1f}" if existing.predicted_home_score else "0.0 - 0.0",
                "over_2_5_prob": existing.over_2_5_prob or 0,
                "confidence": existing.confidence or 0,
                "ev": existing.ev or 0,
                "ev_pass": existing.ev_pass or False,
                "recommendation": existing.recommendation or "",
                "value_bet": value_bet,
                "cold_surprise": getattr(existing, 'cold_surprise', None),
                "trap_alert": getattr(existing, 'trap_alert', None),
                "odds": odds_info,
            })
            continue
        
        # 判断是否为K联赛
        if is_kleague_match(match.league):
            # K联赛专用预测
            league_code = get_league_code(match.league)
            kleague_predictor = KLeaguePredictor(league_code)
            
            match_data = {
                'match_id': match.id,
                'home_team': m.home_team.name if m.home_team else "未知",
                'away_team': m.away_team.name if m.away_team else "未知",
                'match_date': match.match_time.strftime('%Y-%m-%d') if match.match_time else '',
                'league': league_code,
            }
            
            kleague_result = kleague_predictor.predict_full_match(match_data)
            
            # 获取赔率数据
            odds = db.query(Odds).filter(Odds.match_id == match.id).first()
            odds_data = {}
            if odds:
                odds_data = {
                    "home_win": odds.home_win,
                    "draw": odds.draw,
                    "away_win": odds.away_win,
                    "handicap_home_win": odds.handicap_home,
                    "handicap_draw": odds.handicap_draw,
                    "handicap_away_win": odds.handicap_away,
                    "handicap": odds.handicap,
                }
            
            # 保存
            # 计算预测方向
            probs = {
                'home_win': kleague_result['predictions']['direction']['home_win_prob'],
                'draw': kleague_result['predictions']['direction']['draw_prob'],
                'away_win': kleague_result['predictions']['direction']['away_win_prob'],
            }
            predicted_direction = max(probs, key=probs.get)
            
            prediction = Prediction(
                match_id=match.id,
                model_version=f"kleague_{league_code}",
                home_win_prob=kleague_result['predictions']['direction']['home_win_prob'],
                draw_prob=kleague_result['predictions']['direction']['draw_prob'],
                away_win_prob=kleague_result['predictions']['direction']['away_win_prob'],
                predicted_home_score=kleague_result['predictions']['score']['expected_home_goals'],
                predicted_away_score=kleague_result['predictions']['score']['expected_away_goals'],
                over_2_5_prob=kleague_result['predictions']['over_under']['over_prob'],
                confidence=kleague_result['confidence_score'] / 100,
                recommendation=kleague_result['final_recommendation']['summary'],
                predicted_direction=predicted_direction,
                ev=kleague_result.get('ev', 0) or 0,
                ev_pass=kleague_result.get('ev_pass', False) or False,
            )
            db.add(prediction)
            
            results.append({
                "match_id": match.id,
                "league": match.league,
                "period": match.period or "",
                "match_num": match.match_num or "",
                "league_code": league_code,
                "is_kleague": True,
                "home_team": m.home_team.name if m.home_team else "未知",
                "away_team": m.away_team.name if m.away_team else "未知",
                "match_time": match.match_time.isoformat() if match.match_time else None,
                "home_win_prob": kleague_result['predictions']['direction']['home_win_prob'],
                "draw_prob": kleague_result['predictions']['direction']['draw_prob'],
                "away_win_prob": kleague_result['predictions']['direction']['away_win_prob'],
                "predicted_score": f"{kleague_result['predictions']['score']['expected_home_goals']:.1f} - {kleague_result['predictions']['score']['expected_away_goals']:.1f}",
                "over_2_5_prob": kleague_result['predictions']['over_under']['over_prob'],
                "confidence": kleague_result['confidence_score'] / 100,
                "ev": kleague_result.get('ev', 0) or 0,
                "ev_pass": kleague_result.get('ev_pass', False) or False,
                "recommendation": kleague_result['final_recommendation']['summary'],
                "odds": odds_data,
                "six_dimension": {
                    "direction": kleague_result['predictions']['direction']['recommended'],
                    "over_under": kleague_result['predictions']['over_under']['recommended'],
                    "handicap": kleague_result['predictions']['handicap'].get('signal', '无'),
                    "score": kleague_result['predictions']['score']['recommended_score'],
                    "half_full_time": kleague_result['predictions']['half_full_time']['recommended'],
                },
            })
            kleague_count += 1
        else:
            # 通用预测（v2.0: 创建带联赛参数的引擎）
            engine = PredictionEngine(league=match.league)
            result = engine.predict(match.id, db, league=match.league)
            if result:
                # 获取赔率用于计算价值发现
                odds = db.query(Odds).filter(Odds.match_id == match.id).first()
                discovery_info = calculate_discovery(
                    result.home_win_prob, result.draw_prob, result.away_win_prob, odds
                )
                
                # 计算预测方向
                probs = {
                    'home_win': result.home_win_prob,
                    'draw': result.draw_prob,
                    'away_win': result.away_win_prob,
                }
                predicted_direction = max(probs, key=probs.get)
                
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
                    # 价值发现
                    is_discovery=discovery_info['is_discovery'],
                    discovery_direction=discovery_info['discovery_direction'],
                    discovery_ev=discovery_info['discovery_ev'],
                    # EV加权
                    ev=getattr(result, 'ev', 0) or 0,
                    ev_pass=getattr(result, 'ev_pass', False) or False,
                )
                db.add(prediction)
                # 先提交预测记录，避免后续分析保存失败回滚时连带丢失
                db.commit()

                # 同时保存完整分析记录到 prediction_analysis 表
                try:
                    _save_prediction_analysis(db, m, result)
                except Exception as e:
                    import logging
                    logging.getLogger(__name__).warning(f"批量预测保存分析记录失败: {e}")

                results.append({
                    "match_id": match.id,
                    "league": match.league,
                    "period": match.period or "",
                    "match_num": match.match_num or "",
                    "is_kleague": False,
                    "home_team": m.home_team.name if m.home_team else "未知",
                    "away_team": m.away_team.name if m.away_team else "未知",
                    "match_time": match.match_time.isoformat() if match.match_time else None,
                    "home_win_prob": result.home_win_prob,
                    "draw_prob": result.draw_prob,
                    "away_win_prob": result.away_win_prob,
                    "predicted_score": f"{result.predicted_home_score:.1f} - {result.predicted_away_score:.1f}",
                    "over_2_5_prob": result.over_2_5_prob,
                    "confidence": result.confidence,
                    "ev": getattr(result, 'ev', 0) or 0,
                    "ev_pass": getattr(result, 'ev_pass', False) or False,
                    "recommendation": result.recommendation,
                    "value_bet": result.value_bet,
                    "cold_surprise": getattr(result, 'cold_surprise', None),
                    "trap_alert": getattr(result, 'trap_alert', None),
                    # v3.0 新增
                    "arbitration": getattr(result, 'arbitration', {}),
                    "multi_model": getattr(result, 'multi_model', {}),
                    # 赔率数据
                    "odds": {
                        "home_win": result.odds.get("home_win") if result.odds else None,
                        "draw": result.odds.get("draw") if result.odds else None,
                        "away_win": result.odds.get("away_win") if result.odds else None,
                        "handicap_home_win": result.odds.get("handicap_home_win") if result.odds else None,
                        "handicap_draw": result.odds.get("handicap_draw") if result.odds else None,
                        "handicap_away_win": result.odds.get("handicap_away_win") if result.odds else None,
                        "handicap": result.odds.get("handicap") if result.odds else None,
                    },
                })
                general_count += 1

    db.commit()

    # ============ 自动生成每日2串1（幂等，失败不影响预测返回）============
    daily_parlay_info = None
    try:
        from datetime import date as _date
        from app.services.daily_parlay import get_daily_parlay_service
        dp_result = get_daily_parlay_service().generate_daily_parlay(db, _date.today().isoformat())
        daily_parlay_info = {
            "generated": dp_result.get("generated", False),
            "message": dp_result.get("message", ""),
        }
    except Exception as e:
        import logging as _logging
        _logging.getLogger(__name__).warning(f"每日2串1自动生成失败: {e}")

    return {
        "total": len(results),
        "skipped": skipped_count,
        "kleague_count": kleague_count,
        "general_count": general_count,
        "predictions": results,
        "model_version": MODEL_VERSION,
        "daily_parlay": daily_parlay_info,
    }


@router.post("/predict-all-complete")
def predict_all_complete(db: Session = Depends(get_db)):
    """补全所有未预测的比赛（包括已结束但无预测记录的）"""
    from app.models.odds import Odds
    from datetime import datetime
    
    results = {
        "created": [],      # 新创建预测的比赛
        "already": [],      # 已有预测的比赛
        "no_data": [],      # 数据不足无法预测的比赛
        "no_odds": [],      # 无赔率数据的比赛
    }
    
    # 获取所有比赛（不管状态）
    all_matches = db.query(Match).options(
        joinedload(Match.home_team), 
        joinedload(Match.away_team)
    ).all()
    
    for match in all_matches:
        # 检查是否已有预测记录
        existing_preds = db.query(Prediction).filter(
            Prediction.match_id == match.id
        ).count()
        
        if existing_preds > 0:
            results["already"].append({
                "match_id": match.id,
                "teams": f"{match.home_team.name if match.home_team else '?'} vs {match.away_team.name if match.away_team else '?'}",
                "status": match.status.value if match.status else 'unknown',
                "existing_count": existing_preds,
            })
            continue
        
        # 检查是否有赔率数据
        odds = db.query(Odds).filter(Odds.match_id == match.id).first()
        if not odds:
            results["no_odds"].append({
                "match_id": match.id,
                "teams": f"{match.home_team.name if match.home_team else '?'} vs {match.away_team.name if match.away_team else '?'}",
                "status": match.status.value if match.status else 'unknown',
            })
            continue
        
        try:
            # 判断是否为K联赛
            if is_kleague_match(match.league):
                league_code = get_league_code(match.league)
                kleague_predictor = KLeaguePredictor(league_code)
                
                match_data = {
                    'match_id': match.id,
                    'home_team': match.home_team.name if match.home_team else "未知",
                    'away_team': match.away_team.name if match.away_team else "未知",
                    'match_date': match.match_time.strftime('%Y-%m-%d') if match.match_time else '',
                    'league': league_code,
                }
                
                odds_data = {
                    'home_odds': odds.home_odds,
                    'draw_odds': odds.draw_odds,
                    'away_odds': odds.away_odds,
                }
                
                kleague_result = kleague_predictor.predict_full_match(match_data, odds_data)
                
                # 计算EV和发现
                home_prob = kleague_result['predictions']['direction']['home_win_prob']
                draw_prob = kleague_result['predictions']['direction']['draw_prob']
                away_prob = kleague_result['predictions']['direction']['away_win_prob']
                discovery_info = calculate_discovery(home_prob, draw_prob, away_prob, odds)
                
                # 计算预测方向
                probs = {'home_win': home_prob, 'draw': draw_prob, 'away_win': away_prob}
                predicted_direction = max(probs, key=probs.get)
                
                # 保存预测
                prediction = Prediction(
                    match_id=match.id,
                    model_version=f"kleague_{league_code}",
                    home_win_prob=home_prob,
                    draw_prob=draw_prob,
                    away_win_prob=away_prob,
                    predicted_home_score=kleague_result['predictions']['score']['expected_home_goals'],
                    predicted_away_score=kleague_result['predictions']['score']['expected_away_goals'],
                    over_2_5_prob=kleague_result['predictions']['over_under']['over_prob'],
                    confidence=kleague_result['confidence_score'] / 100,
                    recommendation=kleague_result['final_recommendation']['summary'],
                    predicted_direction=predicted_direction,
                    is_discovery=discovery_info['is_discovery'],
                    discovery_direction=discovery_info['discovery_direction'],
                    discovery_ev=discovery_info['discovery_ev'],
                    ev=kleague_result.get('ev', 0) or 0,
                    ev_pass=kleague_result.get('ev_pass', False) or False,
                )
                db.add(prediction)
                
                results["created"].append({
                    "match_id": match.id,
                    "teams": f"{match.home_team.name if match.home_team else '?'} vs {match.away_team.name if match.away_team else '?'}",
                    "status": match.status.value if match.status else 'unknown',
                    "league": match.league,
                    "model": f"kleague_{league_code}",
                })
            else:
                # 通用预测（v2.0: 创建带联赛参数的引擎）
                engine = PredictionEngine(league=match.league)
                result = engine.predict(match.id, db, league=match.league)
                if result:
                    # 计算EV和发现
                    discovery_info = calculate_discovery(
                        result.home_win_prob, result.draw_prob, result.away_win_prob, odds
                    )
                    
                    # 计算预测方向
                    probs = {
                        'home_win': result.home_win_prob,
                        'draw': result.draw_prob,
                        'away_win': result.away_win_prob,
                    }
                    predicted_direction = max(probs, key=probs.get)
                    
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
                        is_discovery=discovery_info['is_discovery'],
                        discovery_direction=discovery_info['discovery_direction'],
                        discovery_ev=discovery_info['discovery_ev'],
                        ev=getattr(result, 'ev', 0) or 0,
                        ev_pass=getattr(result, 'ev_pass', False) or False,
                    )
                    db.add(prediction)
                    
                    results["created"].append({
                        "match_id": match.id,
                        "teams": f"{match.home_team.name if match.home_team else '?'} vs {match.away_team.name if match.away_team else '?'}",
                        "status": match.status.value if match.status else 'unknown',
                        "league": match.league,
                        "model": MODEL_VERSION,
                    })
                else:
                    results["no_data"].append({
                        "match_id": match.id,
                        "teams": f"{match.home_team.name if match.home_team else '?'} vs {match.away_team.name if match.away_team else '?'}",
                        "status": match.status.value if match.status else 'unknown',
                        "league": match.league,
                    })
        except Exception as e:
            results["no_data"].append({
                "match_id": match.id,
                "teams": f"{match.home_team.name if match.home_team else '?'} vs {match.away_team.name if match.away_team else '?'}",
                "status": match.status.value if match.status else 'unknown',
                "league": match.league,
                "error": str(e),
            })
    
    db.commit()
    
    return {
        "summary": {
            "total_created": len(results["created"]),
            "total_already": len(results["already"]),
            "total_no_data": len(results["no_data"]),
            "total_no_odds": len(results["no_odds"]),
        },
        "details": results,
    }


@router.get("/", response_model=List[dict])
def get_predictions(page: int = 1, size: int = 20, db: Session = Depends(get_db)):
    """获取预测历史"""
    offset = (page - 1) * size
    predictions = (
        db.query(Prediction)
        .order_by(Prediction.created_at.desc())
        .offset(offset)
        .limit(size)
        .all()
    )
    return [
        {
            "id": p.id,
            "match_id": p.match_id,
            "model_version": p.model_version,
            "home_win_prob": p.home_win_prob,
            "draw_prob": p.draw_prob,
            "away_win_prob": p.away_win_prob,
            "predicted_home_score": p.predicted_home_score,
            "predicted_away_score": p.predicted_away_score,
            "over_2_5_prob": p.over_2_5_prob,
            "confidence": p.confidence,
            "recommendation": p.recommendation,
            "predicted_direction": p.predicted_direction,
            "is_correct": p.is_correct,
            "ev": p.ev,
            "ev_pass": p.ev_pass,
            "created_at": p.created_at.isoformat() if p.created_at else None,
        }
        for p in predictions
    ]


@router.get("/accuracy")
def get_accuracy(db: Session = Depends(get_db)):
    """获取预测准确率统计"""
    stats = db.query(PredictionAccuracy).order_by(PredictionAccuracy.date.desc()).all()
    total = sum(s.total_predictions for s in stats)
    correct = sum(s.correct_predictions for s in stats)
    return {
        "total_predictions": total,
        "correct_predictions": correct,
        "accuracy_rate": round(correct / total * 100, 2) if total > 0 else 0,
        "model_version": MODEL_VERSION,
    }


@router.get("/accuracy/by-recommendation")
def get_accuracy_by_recommendation(db: Session = Depends(get_db)):
    """获取按推荐级别分类的命中率统计"""
    # 获取所有已结算的预测（有is_correct标记）
    predictions = db.query(Prediction).filter(
        Prediction.is_correct.isnot(None)
    ).all()
    
    # 按推荐级别分类统计
    categories = {
        "strong": {"total": 0, "correct": 0, "name": "强烈推荐"},
        "normal": {"total": 0, "correct": 0, "name": "普通推荐"},
        "other": {"total": 0, "correct": 0, "name": "其他"},
    }
    
    for p in predictions:
        rec = p.recommendation or ""
        if "强烈" in rec:
            cat = "strong"
        elif "推荐" in rec:
            cat = "normal"
        else:
            cat = "other"
        
        categories[cat]["total"] += 1
        if p.is_correct:
            categories[cat]["correct"] += 1
    
    # 计算命中率
    result = {}
    for key, data in categories.items():
        hit_rate = round(data["correct"] / data["total"] * 100, 2) if data["total"] > 0 else 0
        result[key] = {
            "name": data["name"],
            "total": data["total"],
            "correct": data["correct"],
            "hit_rate": hit_rate,
        }
    
    # 计算发现命中率（与命中率统计页面一致）
    discovery_preds = db.query(Prediction).filter(
        Prediction.is_discovery == True,
        Prediction.discovery_correct.isnot(None)
    ).all()
    discovery_total = len(discovery_preds)
    discovery_correct = sum(1 for p in discovery_preds if p.discovery_correct)
    discovery_hit_rate = round(discovery_correct / discovery_total * 100, 2) if discovery_total > 0 else 0
    result["discovery"] = {
        "name": "发现命中率",
        "total": discovery_total,
        "correct": discovery_correct,
        "hit_rate": discovery_hit_rate,
    }
    
    return result


@router.get("/accuracy/by-confidence-level")
def get_accuracy_by_confidence_level(db: Session = Depends(get_db)):
    """获取按置信度等级分类的命中率统计"""
    # 获取所有已结算的预测（有is_correct标记且有置信度）
    predictions = db.query(Prediction).filter(
        Prediction.is_correct.isnot(None),
        Prediction.confidence.isnot(None)
    ).all()
    
    # 按置信度等级分类
    # A级(强置信): confidence >= 0.7 (70%)
    # B级(中置信): 0.5 <= confidence < 0.7
    # C级(低置信): confidence < 0.5
    categories = {
        "A": {"total": 0, "correct": 0, "name": "A级(强置信≥70%)", "color": "#f5222d", "icon": "🔥"},
        "B": {"total": 0, "correct": 0, "name": "B级(中置信50-70%)", "color": "#fa8c16", "icon": "⚡"},
        "C": {"total": 0, "correct": 0, "name": "C级(低置信<50%)", "color": "#52c41a", "icon": "🌱"},
    }
    
    for p in predictions:
        conf = p.confidence or 0
        if conf >= 0.7:
            cat = "A"
        elif conf >= 0.5:
            cat = "B"
        else:
            cat = "C"
        
        categories[cat]["total"] += 1
        if p.is_correct:
            categories[cat]["correct"] += 1
    
    # 计算命中率
    result = {}
    for key, data in categories.items():
        hit_rate = round(data["correct"] / data["total"] * 100, 2) if data["total"] > 0 else 0
        result[key] = {
            "level": key,
            "name": data["name"],
            "color": data["color"],
            "icon": data["icon"],
            "total": data["total"],
            "correct": data["correct"],
            "hit_rate": hit_rate,
        }
    
    # 同时返回按推荐级别的统计（简化版：5星/4星/3星/观望）
    rec_categories = {
        "5star": {"total": 0, "correct": 0, "name": "⭐⭐⭐⭐⭐五星级", "color": "#f5222d", "icon": "5星"},
        "4star": {"total": 0, "correct": 0, "name": "⭐⭐⭐⭐四星级", "color": "#fa8c16", "icon": "4星"},
        "3star": {"total": 0, "correct": 0, "name": "⭐⭐⭐三星级", "color": "#1890ff", "icon": "3星"},
        "watch": {"total": 0, "correct": 0, "name": "观望", "color": "#999999", "icon": "观望"},
    }
    
    all_preds = db.query(Prediction).filter(
        Prediction.is_correct.isnot(None)
    ).all()
    
    for p in all_preds:
        rec = p.recommendation or ""
        # 按星级和推荐类型分类
        if "⭐⭐⭐⭐⭐" in rec:
            cat = "5star"
        elif "⭐⭐⭐⭐" in rec:
            cat = "4star"
        elif "⭐⭐⭐" in rec:
            cat = "3star"
        else:
            # 其他所有推荐（包括观望、历史记录等）都归为观望
            cat = "watch"
        
        rec_categories[cat]["total"] += 1
        if p.is_correct:
            rec_categories[cat]["correct"] += 1
    
    # 计算推荐级别命中率
    for key, data in rec_categories.items():
        hit_rate = round(data["correct"] / data["total"] * 100, 2) if data["total"] > 0 else 0
        result[key] = {
            "level": key,
            "name": data["name"],
            "color": data["color"],
            "icon": data["icon"],
            "total": data["total"],
            "correct": data["correct"],
            "hit_rate": hit_rate,
        }
    
    # 添加EV门禁统计（v3.0新功能）
    ev_preds = db.query(Prediction).filter(
        Prediction.is_correct.isnot(None),
        Prediction.ev_pass == True  # 只统计通过EV门禁的
    ).all()
    
    ev_total = len(ev_preds)
    ev_correct = sum(1 for p in ev_preds if p.is_correct)
    ev_hit_rate = round(ev_correct / ev_total * 100, 2) if ev_total > 0 else 0
    
    result["ev_gate"] = {
        "level": "ev_gate",
        "name": "EV门禁(40%≤置信度<50%, 0%<EV<25%)",
        "color": "#722ed1",
        "icon": "EV",
        "total": ev_total,
        "correct": ev_correct,
        "hit_rate": ev_hit_rate,
    }
    
    return result


@router.get("/recent")
def get_recent_predictions_with_results(
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """获取有赛果的预测记录（用于命中率统计页面，每场比赛只返回最新一条）"""
    from app.models.team import Match, MatchStatus
    from sqlalchemy import func, and_
    
    # 首先获取每场比赛最新预测的ID
    # 使用子查询找到每场比赛最新预测的ID
    subquery = db.query(
        Prediction.match_id,
        func.max(Prediction.id).label('max_id')
    ).group_by(Prediction.match_id).subquery()
    
    # 获取所有已结束且有比分的比赛的预测记录
    predictions = db.query(Prediction).join(
        Match, Prediction.match_id == Match.id
    ).join(
        subquery,
        and_(
            Prediction.match_id == subquery.c.match_id,
            Prediction.id == subquery.c.max_id
        )
    ).options(
        joinedload(Prediction.match).joinedload(Match.home_team),
        joinedload(Prediction.match).joinedload(Match.away_team)
    ).filter(
        Match.status == MatchStatus.FINISHED,
        Match.home_score.isnot(None)
    ).order_by(
        Match.match_time.desc()
    ).limit(limit).all()
    
    results = []
    for p in predictions:
        match = p.match
        if not match or not match.home_team or not match.away_team:
            continue
        
        # 获取赔率
        odds_record = db.query(Odds).filter(Odds.match_id == match.id).first()
        
        # 计算实际比赛结果
        if match.home_score > match.away_score:
            actual_result = "home_win"
        elif match.home_score < match.away_score:
            actual_result = "away_win"
        else:
            actual_result = "draw"
        
        # 获取赔率和概率
        odds_val = None
        prob_val = None
        home_prob = p.home_win_prob or 0
        away_prob = p.away_win_prob or 0
        draw_prob = p.draw_prob or 0
        
        if odds_record:
            # 根据预测推荐获取对应赔率
            rec = p.recommendation or ""
            if "胜" in rec:
                odds_val = odds_record.home_win
                prob_val = home_prob
            elif "负" in rec:
                odds_val = odds_record.away_win
                prob_val = away_prob
            elif "平" in rec:
                odds_val = odds_record.draw
                prob_val = draw_prob
            
            # 计算推荐方向的EV（仅用于展示）
            ev_home = (home_prob * odds_record.home_win) - 1 if odds_record.home_win else 0
            ev_away = (away_prob * odds_record.away_win) - 1 if odds_record.away_win else 0
            ev_draw = (draw_prob * odds_record.draw) - 1 if odds_record.draw else 0
            
            evs = {"home_win": ev_home, "away_win": ev_away, "draw": ev_draw}
        else:
            evs = {"home_win": 0, "away_win": 0, "draw": 0}
        
        # 直接使用数据库中已计算好的值
        is_correct = p.is_correct
        is_discovery = p.is_discovery or False
        discovery_direction = p.discovery_direction
        discovery_correct = p.discovery_correct
        
        # 如果is_correct为None但比赛已有比分，实时计算并回写
        if is_correct is None and match.home_score is not None:
            # 使用数据库中存储的预测方向
            predicted_result = p.predicted_direction or "home_win"
            is_correct = (predicted_result == actual_result)
            p.is_correct = is_correct
            db.commit()
        
        # 如果数据库中discovery字段为空（未计算过），则实时计算并回写
        if p.is_discovery is None and odds_record:
            disc = calculate_discovery(home_prob, draw_prob, away_prob, odds_record)
            is_discovery = disc['is_discovery']
            discovery_direction = disc['discovery_direction']
            # 比赛已有结果，计算discovery_correct
            if is_discovery and discovery_direction:
                discovery_correct = (discovery_direction == actual_result)
            else:
                discovery_correct = None
            # 回写数据库
            p.is_discovery = is_discovery
            p.discovery_direction = discovery_direction
            p.discovery_ev = disc['discovery_ev']
            p.discovery_correct = discovery_correct
            db.commit()
        
        # 获取推荐方向对应的EV
        rec = p.recommendation or ""
        if "胜" in rec and "客" in rec:
            rec_key = "away_win"
        elif "胜" in rec:
            rec_key = "home_win"
        elif "平" in rec:
            rec_key = "draw"
        else:
            rec_key = "home_win"
        
        # 获取发现方向的赔率和概率
        discovery_odds = None
        discovery_prob = None
        discovery_ev_val = p.discovery_ev
        if discovery_direction and odds_record:
            if discovery_direction == 'home_win':
                discovery_odds = odds_record.home_win
                discovery_prob = home_prob
            elif discovery_direction == 'away_win':
                discovery_odds = odds_record.away_win
                discovery_prob = away_prob
            elif discovery_direction == 'draw':
                discovery_odds = odds_record.draw
                discovery_prob = draw_prob
            # 如果discovery_ev为空，用偏差公式实时计算
            if discovery_ev_val is None and odds_record:
                if discovery_direction == 'home_win' and odds_record.home_win:
                    discovery_ev_val = home_prob - 1.0 / odds_record.home_win
                elif discovery_direction == 'away_win' and odds_record.away_win:
                    discovery_ev_val = away_prob - 1.0 / odds_record.away_win
                elif discovery_direction == 'draw' and odds_record.draw:
                    discovery_ev_val = draw_prob - 1.0 / odds_record.draw
        
        results.append({
            "id": p.id,
            "match_id": p.match_id,
            "recommendation": p.recommendation or "",
            "predicted_direction": p.predicted_direction or "",
            "confidence": p.confidence,
            "is_correct": is_correct,
            "home_team": match.home_team.name,
            "away_team": match.away_team.name,
            "home_score": match.home_score,
            "away_score": match.away_score,
            "predicted_home": round(p.predicted_home_score, 1) if p.predicted_home_score else 0,
            "predicted_away": round(p.predicted_away_score, 1) if p.predicted_away_score else 0,
            "odds": odds_val,
            "odds_home": odds_record.home_win if odds_record else None,
            "odds_draw": odds_record.draw if odds_record else None,
            "odds_away": odds_record.away_win if odds_record else None,
            "handicap_home": odds_record.handicap_home if odds_record else None,
            "handicap_draw": odds_record.handicap_draw if odds_record else None,
            "handicap_away": odds_record.handicap_away if odds_record else None,
            "handicap": odds_record.handicap if odds_record else None,
            "prob": round(prob_val, 2) if prob_val else 0,
            "ev": round(evs.get(rec_key, 0), 4),
            "is_discovery": is_discovery,
            "discovery_direction": discovery_direction,
            "discovery_ev": round(discovery_ev_val, 4) if discovery_ev_val else None,
            "discovery_odds": discovery_odds,
            "discovery_prob": round(discovery_prob, 2) if discovery_prob else None,
            "discovery_correct": discovery_correct,
            "match_date": match.match_time.strftime('%Y-%m-%d') if match.match_time else None,
            "created_at": p.created_at.strftime('%Y-%m-%d %H:%M') if p.created_at else None,
            "league": match.league,
            "home_win_prob": round(home_prob, 2),
            "away_win_prob": round(away_prob, 2),
            "draw_prob": round(draw_prob, 2),
        })
    
    return results


@router.put("/{prediction_id}/discovery-correct")
async def correct_discovery(
    prediction_id: int,
    correct: bool,
    db: Session = Depends(get_db)
):
    """手动矫正发现命中状态"""
    pred = db.query(Prediction).filter(Prediction.id == prediction_id).first()
    if not pred:
        raise HTTPException(status_code=404, detail="预测记录不存在")
    
    old_val = pred.discovery_correct
    pred.discovery_correct = correct
    db.commit()
    
    return {
        "success": True,
        "message": f"发现命中状态已矫正: {old_val} → {correct}",
        "prediction_id": prediction_id,
        "discovery_correct": correct,
    }


# ============================================================
# 历史分析记录API
# ============================================================

@router.get("/analysis/{match_id}")
def get_prediction_analysis(
    match_id: int,
    db: Session = Depends(get_db)
):
    """
    获取指定比赛的完整分析记录
    """
    analysis = db.query(PredictionAnalysis).filter(
        PredictionAnalysis.match_id == match_id
    ).first()
    
    if not analysis:
        raise HTTPException(status_code=404, detail="分析记录不存在")
    
    return _format_analysis_response(analysis)


@router.get("/analysis/history")
def get_analysis_history(
    page: int = 1,
    size: int = 20,
    league: str = None,
    has_result: bool = None,
    db: Session = Depends(get_db)
):
    """
    获取历史分析记录列表
    支持按联赛筛选、按是否有赛果筛选、分页
    """
    query = db.query(PredictionAnalysis)
    
    if league:
        query = query.filter(PredictionAnalysis.league_code == league)
    
    if has_result is not None:
        if has_result:
            query = query.filter(PredictionAnalysis.actual_score_home != None)
        else:
            query = query.filter(PredictionAnalysis.actual_score_home == None)
    
    total = query.count()
    offset = (page - 1) * size
    
    records = query.order_by(
        PredictionAnalysis.created_at.desc()
    ).offset(offset).limit(size).all()
    
    return {
        "total": total,
        "page": page,
        "size": size,
        "records": [_format_analysis_response(r) for r in records]
    }


@router.get("/analysis/compare/{match_id}")
def compare_analysis_versions(
    match_id: int,
    db: Session = Depends(get_db)
):
    """
    对比同一比赛的不同预测版本
    如果有多个版本的预测记录，返回对比数据
    """
    # 获取该比赛的所有分析记录
    analyses = db.query(PredictionAnalysis).filter(
        PredictionAnalysis.match_id == match_id
    ).order_by(PredictionAnalysis.created_at.desc()).all()
    
    if not analyses:
        raise HTTPException(status_code=404, detail="没有找到分析记录")
    
    if len(analyses) == 1:
        return {
            "match_id": match_id,
            "single_version": True,
            "records": [_format_analysis_response(analyses[0])]
        }
    
    # 多版本对比
    return {
        "match_id": match_id,
        "single_version": False,
        "records": [_format_analysis_response(a) for a in analyses]
    }


def _format_analysis_response(analysis: PredictionAnalysis) -> dict:
    """
    格式化分析记录为API响应格式
    包含因子贡献度计算
    """
    import json
    
    # 计算各因子对最终概率的贡献度
    factor_contributions = _calculate_factor_contributions(analysis)
    
    # 解析JSON字段
    form_home_records = []
    form_away_records = []
    h2h_records = []
    
    if analysis.form_home_records:
        try:
            form_home_records = json.loads(analysis.form_home_records)
        except:
            pass
    
    if analysis.form_away_records:
        try:
            form_away_records = json.loads(analysis.form_away_records)
        except:
            pass
    
    if analysis.h2h_records:
        try:
            h2h_records = json.loads(analysis.h2h_records)
        except:
            pass
    
    return {
        # 基本信息
        "id": analysis.id,
        "match_id": analysis.match_id,
        "created_at": analysis.created_at.isoformat() if analysis.created_at else None,
        "model_version": analysis.model_version,
        "league_code": analysis.league_code,
        "home_team": analysis.home_team,
        "away_team": analysis.away_team,
        
        # ELO因子
        "elo": {
            "home": analysis.elo_home,
            "away": analysis.elo_away,
            "prob_home": analysis.elo_prob_home,
            "prob_draw": analysis.elo_prob_draw,
            "prob_away": analysis.elo_prob_away,
        },
        
        # 赔率因子
        "odds": {
            "home": analysis.odds_home,
            "draw": analysis.odds_draw,
            "away": analysis.odds_away,
            "prob_home": analysis.odds_prob_home,
            "prob_draw": analysis.odds_prob_draw,
            "prob_away": analysis.odds_prob_away,
        },
        
        # 近况因子
        "form": {
            "prob_home": analysis.form_prob_home,
            "prob_draw": analysis.form_prob_draw,
            "prob_away": analysis.form_prob_away,
            "home_records": form_home_records,
            "away_records": form_away_records,
        },
        
        # 交锋因子
        "h2h": {
            "prob_home": analysis.h2h_prob_home,
            "prob_draw": analysis.h2h_prob_draw,
            "prob_away": analysis.h2h_prob_away,
            "records": h2h_records,
        },
        
        # 伤停因子
        "injury": {
            "home_penalty": analysis.injury_home_penalty,
            "away_penalty": analysis.injury_away_penalty,
        },
        
        # 联赛特性
        "league_baseline": {
            "home": analysis.league_home_baseline,
            "draw": analysis.league_draw_baseline,
            "away": analysis.league_away_baseline,
            "home_advantage": analysis.league_home_advantage,
        },
        
        # 因子权重
        "weights": {
            "elo": analysis.weight_elo,
            "odds": analysis.weight_odds,
            "form": analysis.weight_form,
            "h2h": analysis.weight_h2h,
            "injury": analysis.weight_injury,
            "league": analysis.weight_league,
        },
        
        # 因子贡献度（可视化用）
        "factor_contributions": factor_contributions,
        
        # 最终预测
        "final_prob": {
            "home": analysis.final_prob_home,
            "draw": analysis.final_prob_draw,
            "away": analysis.final_prob_away,
        },
        
        # 置信度
        "confidence": {
            "value": analysis.confidence,
            "prob_diff": analysis.prob_diff,
            "agreement": analysis.factor_agreement,
            "pass_gate": bool(analysis.confidence_pass),
        },
        
        # 推荐
        "recommendation": {
            "text": analysis.recommendation,
            "level": analysis.recommendation_level,
        },
        
        # 价值发现
        "discovery": {
            "is_discovery": bool(analysis.is_discovery),
            "direction": analysis.discovery_direction,
            "deviation": analysis.discovery_deviation,
            "odds": analysis.discovery_odds,
            "prob": analysis.discovery_prob,
        },
        
        # 比分预测
        "prediction": {
            "score": analysis.predicted_score,
            "home_goals": analysis.predicted_home_goals,
            "away_goals": analysis.predicted_away_goals,
            "over_2_5_prob": analysis.over_2_5_prob,
        },
        
        # 实际结果
        "actual": {
            "home_score": analysis.actual_score_home,
            "away_score": analysis.actual_score_away,
            "result": analysis.actual_result,
            "is_correct": analysis.is_correct,
        } if analysis.actual_score_home is not None else None,
        
        # 更新时间
        "updated_at": analysis.analysis_updated_at.isoformat() if analysis.analysis_updated_at else None,
    }


def _calculate_factor_contributions(analysis: PredictionAnalysis) -> dict:
    """
    计算各因子对最终概率的贡献度
    用于前端可视化展示
    
    贡献度 = 因子概率 × 因子权重
    """
    # 获取权重
    w_elo = analysis.weight_elo or 0.25
    w_odds = analysis.weight_odds or 0.20
    w_form = analysis.weight_form or 0.30
    w_h2h = analysis.weight_h2h or 0.10
    w_injury = analysis.weight_injury or 0.10
    w_league = analysis.weight_league or 0.05
    
    # 获取各因子概率（安全处理None）
    elo_home = analysis.elo_prob_home or 0
    elo_draw = analysis.elo_prob_draw or 0
    elo_away = analysis.elo_prob_away or 0
    odds_home = analysis.odds_prob_home or 0
    odds_draw = analysis.odds_prob_draw or 0
    odds_away = analysis.odds_prob_away or 0
    form_home = analysis.form_prob_home or 0
    form_draw = analysis.form_prob_draw or 0
    form_away = analysis.form_prob_away or 0
    h2h_home = analysis.h2h_prob_home or 0
    h2h_draw = analysis.h2h_prob_draw or 0
    h2h_away = analysis.h2h_prob_away or 0
    league_home = analysis.league_home_baseline or 0.33
    league_draw = analysis.league_draw_baseline or 0.33
    league_away = analysis.league_away_baseline or 0.33
    
    # 计算总权重（用于归一化）
    total_weight = w_elo + w_odds + w_form + w_h2h + w_injury + w_league
    
    # 各因子贡献度（按方向）
    contributions = {
        "elo": {
            "home": elo_home * w_elo,
            "draw": elo_draw * w_elo,
            "away": elo_away * w_elo,
            "weight": w_elo,
            "weight_percent": round(w_elo / total_weight * 100, 1),
        },
        "odds": {
            "home": odds_home * w_odds,
            "draw": odds_draw * w_odds,
            "away": odds_away * w_odds,
            "weight": w_odds,
            "weight_percent": round(w_odds / total_weight * 100, 1),
        },
        "form": {
            "home": form_home * w_form,
            "draw": form_draw * w_form,
            "away": form_away * w_form,
            "weight": w_form,
            "weight_percent": round(w_form / total_weight * 100, 1),
        },
        "h2h": {
            "home": h2h_home * w_h2h,
            "draw": h2h_draw * w_h2h,
            "away": h2h_away * w_h2h,
            "weight": w_h2h,
            "weight_percent": round(w_h2h / total_weight * 100, 1),
        },
        "injury": {
            "home": analysis.injury_home_penalty or 0,
            "away": analysis.injury_away_penalty or 0,
            "weight": w_injury,
            "weight_percent": round(w_injury / total_weight * 100, 1),
        },
        "league": {
            "home": league_home * w_league,
            "draw": league_draw * w_league,
            "away": league_away * w_league,
            "weight": w_league,
            "weight_percent": round(w_league / total_weight * 100, 1),
        },
    }
    
    # 最终融合结果
    final_home = sum(contributions[f]["home"] for f in contributions)
    final_draw = sum(contributions[f]["draw"] for f in contributions if f != "injury")
    final_away = sum(contributions[f]["away"] for f in contributions if f != "injury")
    
    # 归一化
    final_total = final_home + final_draw + final_away
    if final_total > 0:
        final_home /= final_total
        final_draw /= final_total
        final_away /= final_total
    
    contributions["final"] = {
        "home": round(final_home, 4),
        "draw": round(final_draw, 4),
        "away": round(final_away, 4),
    }
    
    return contributions


@router.get("/rules")
def get_prediction_rules(db: Session = Depends(get_db)):
    """获取所有预测计算规则"""
    import sqlite3
    
    conn = sqlite3.connect('football_prediction_v2.db')
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT category, rule_key, rule_name, formula, description, config_value, is_active
        FROM prediction_rules
        WHERE is_active = 1
        ORDER BY category, id
    """)
    
    rules = cursor.fetchall()
    conn.close()
    
    # 按分类组织
    categories = {}
    for r in rules:
        cat, key, name, formula, desc, config, active = r
        if cat not in categories:
            categories[cat] = []
        categories[cat].append({
            "key": key,
            "name": name,
            "formula": formula,
            "description": desc,
            "config_value": config,
        })
    
    return {
        "success": True,
        "categories": categories,
        "total": len(rules),
    }
