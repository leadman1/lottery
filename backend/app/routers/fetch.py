"""
竞彩数据采集 API 路由
提供手动触发采集、查看比赛详情、调度器状态等接口
"""

from datetime import date, datetime, timedelta
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.services.jingcai_scraper import JingcaiScraper
from app.services.scheduler import get_scheduler_info, get_collection_history, get_results_history, update_results_schedule

router = APIRouter(prefix="/fetch", tags=["竞彩数据采集"])


@router.post("/daily")
async def fetch_daily(
    target_date: str = Query(None, description="目标日期 YYYY-MM-DD，默认今天"),
    db: Session = Depends(get_db),
):
    """手动触发竞彩全量数据采集"""
    dt = date.fromisoformat(target_date) if target_date else date.today()
    scraper = JingcaiScraper()
    try:
        result = await scraper.run_daily_collection(db, dt)
        result["triggered_by"] = "manual"
        from app.services.scheduler import _save_collection_log
        _save_collection_log("daily_fetch", result, "manual")
        return result
    finally:
        await scraper.close()


@router.post("/results")
async def fetch_results(
    target_date: str = Query(None, description="目标日期 YYYY-MM-DD，默认昨天"),
    db: Session = Depends(get_db),
):
    """手动触发赛果采集（标记比赛为已结束）"""
    dt = date.fromisoformat(target_date) if target_date else (date.today() - timedelta(days=1))
    scraper = JingcaiScraper()
    try:
        result = await scraper.update_match_results(db, dt)
        result["triggered_by"] = "manual"
        return result
    finally:
        await scraper.close()


@router.post("/results/today")
async def fetch_results_today(
    db: Session = Depends(get_db),
):
    """采集今天已结束的比赛（适用于比赛进行中或刚结束的场景）"""
    scraper = JingcaiScraper()
    try:
        # 采集今天的数据
        result = await scraper.update_match_results(db, date.today())
        result["triggered_by"] = "manual_today"
        result["note"] = "已采集今天的赛果（适用于已结束的比赛）"
        return result
    finally:
        await scraper.close()


@router.put("/match/{match_id}/score")
async def update_match_score(
    match_id: int,
    home_score: int = Query(..., description="主队比分"),
    away_score: int = Query(..., description="客队比分"),
    db: Session = Depends(get_db),
):
    """更新比赛比分"""
    from app.models.team import Match, MatchStatus
    
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="比赛不存在")
    
    match.home_score = home_score
    match.away_score = away_score
    match.status = MatchStatus.FINISHED
    match.updated_at = datetime.now()
    db.commit()
    
    # 手动录入比分后尝试结算每日2串1
    parlay_settled = 0
    try:
        from app.services.daily_parlay import get_daily_parlay_service
        settle_result = get_daily_parlay_service().settle_pending(db)
        parlay_settled = settle_result.get("settled_count", 0)
    except Exception:
        pass
    
    return {
        "success": True,
        "message": f"比分已更新: {home_score} - {away_score}",
        "match_id": match_id,
        "home_score": home_score,
        "away_score": away_score,
        "parlay_settled": parlay_settled,
    }


@router.get("/matches")
async def get_collected_matches(
    league: str = Query(None, description="按联赛筛选"),
    status: str = Query(None, description="按状态筛选"),
    limit: int = Query(50, description="返回数量"),
    db: Session = Depends(get_db),
):
    """查询已采集的比赛列表（含赔率摘要）"""
    from app.models.team import Match, MatchStatus
    from app.models.odds import InjurySuspension, HeadToHead, RecentForm
    from sqlalchemy import func as sa_func

    query = db.query(Match).options(
        joinedload(Match.home_team),
        joinedload(Match.away_team),
    )
    if league:
        query = query.filter(Match.league == league)
    if status:
        try:
            status_enum = MatchStatus(status.lower())
            query = query.filter(Match.status == status_enum)
        except ValueError:
            pass  # 无效状态值，忽略筛选

    matches = query.order_by(Match.match_time.desc()).limit(limit).all()

    # 批量查询伤停人数
    match_ids = [m.id for m in matches]
    injury_counts = dict(
        db.query(InjurySuspension.match_id, sa_func.count(InjurySuspension.id))
        .filter(InjurySuspension.match_id.in_(match_ids))
        .group_by(InjurySuspension.match_id)
        .all()
    ) if match_ids else {}

    return {
        "total": len(matches),
        "matches": [
            {
                "id": m.id,
                "league": m.league,
                "round": m.round,
                "period": m.period or "",
                "match_num": m.match_num or "",
                "home_team": m.home_team.name if m.home_team else "未知",
                "away_team": m.away_team.name if m.away_team else "未知",
                "match_time": m.match_time.isoformat() if m.match_time else None,
                "status": m.status.value if m.status else None,
                "home_score": m.home_score,
                "away_score": m.away_score,
                "odds_summary": _odds_summary(m),
                "injury_count": injury_counts.get(m.id, 0),
            }
            for m in matches
        ],
    }


@router.get("/match/{match_id}")
async def get_match_detail(match_id: int, db: Session = Depends(get_db)):
    """
    获取单场比赛的完整详情数据
    包含：全部赔率、特征分析、历史交锋、比赛近况、伤停信息、支持率等
    """
    from app.models.team import Match
    from app.models.odds import (
        Odds, MatchFeature, HeadToHead, RecentForm,
        InjurySuspension, MatchAnalysis,
    )

    match = db.query(Match).options(
        joinedload(Match.home_team),
        joinedload(Match.away_team),
    ).filter(Match.id == match_id).first()

    if not match:
        raise HTTPException(status_code=404, detail="比赛不存在")

    # ... rest of the function
    return get_match_response(match, match_id, db)

    # 赔率
    odds_list = db.query(Odds).filter(Odds.match_id == match_id).all()
    odds_data = []
    for o in odds_list:
        odds_data.append({
            "bookmaker": o.bookmaker,
            "home_win": o.home_win, "draw": o.draw, "away_win": o.away_win,
            "handicap": o.handicap,
            "handicap_home": o.handicap_home,
            "handicap_draw": o.handicap_draw,
            "handicap_away": o.handicap_away,
            "score_odds": o.score_odds,
            "total_goals_odds": o.total_goals_odds,
            "half_full_odds": o.half_full_odds,
            "fetched_at": o.fetched_at.isoformat() if o.fetched_at else None,
        })

    # 特征分析
    feature = db.query(MatchFeature).filter(MatchFeature.match_id == match_id).first()
    feature_data = None
    if feature:
        feature_data = {
            "home_stats": feature.home_stats,
            "away_stats": feature.away_stats,
            "goal_avg": feature.goal_avg,
            "loss_goal_avg": feature.loss_goal_avg,
            "same_home_away": feature.same_home_away,
            "last_match": feature.last_match,
        }

    # 历史交锋
    h2h_records = db.query(HeadToHead).filter(HeadToHead.match_id == match_id).all()
    h2h_data = [
        {
            "match_date": r.match_date,
            "league": r.league,
            "home_team": r.home_team,
            "away_team": r.away_team,
            "full_score": r.full_score,
            "half_score": r.half_score,
            "result": r.result,
            "total_goals": r.total_goals,
        }
        for r in h2h_records
    ]

    # 比赛近况
    form_records = db.query(RecentForm).filter(RecentForm.match_id == match_id).all()
    home_form = [
        {
            "match_date": r.match_date, "league": r.league,
            "home_team": r.home_team, "away_team": r.away_team,
            "full_score": r.full_score, "half_score": r.half_score,
            "result": r.result, "winning_team": r.winning_team,
        }
        for r in form_records if r.team_side == "home"
    ]
    away_form = [
        {
            "match_date": r.match_date, "league": r.league,
            "home_team": r.home_team, "away_team": r.away_team,
            "full_score": r.full_score, "half_score": r.half_score,
            "result": r.result, "winning_team": r.winning_team,
        }
        for r in form_records if r.team_side == "away"
    ]

    # 伤停信息
    injury_records = db.query(InjurySuspension).filter(InjurySuspension.match_id == match_id).all()
    home_injuries = [
        {
            "player_name": r.player_name, "player_number": r.player_number,
            "position": r.position,
            "is_injured": bool(r.is_injured),
            "is_suspended": bool(r.is_suspended),
            "appearances": r.appearances, "starts": r.starts,
        }
        for r in injury_records if r.team_side == "home"
    ]
    away_injuries = [
        {
            "player_name": r.player_name, "player_number": r.player_number,
            "position": r.position,
            "is_injured": bool(r.is_injured),
            "is_suspended": bool(r.is_suspended),
            "appearances": r.appearances, "starts": r.starts,
        }
        for r in injury_records if r.team_side == "away"
    ]

    # 综合分析
    analysis = db.query(MatchAnalysis).filter(MatchAnalysis.match_id == match_id).first()
    analysis_data = None
    if analysis:
        analysis_data = {
            "support_rate": analysis.support_rate,
            "odds_history": analysis.odds_history,
            "standings": analysis.standings,
            "future_matches": analysis.future_matches,
            "top_players": analysis.top_players,
        }

    return {
        "match": {
            "id": match.id,
            "league": match.league,
            "round": match.round,
            "season": match.season,
            "home_team": match.home_team.name if match.home_team else "未知",
            "away_team": match.away_team.name if match.away_team else "未知",
            "match_time": match.match_time.isoformat() if match.match_time else None,
            "status": match.status.value if match.status else None,
            "home_score": match.home_score,
            "away_score": match.away_score,
            "external_id": match.external_id,
        },
        "odds": odds_data,
        "feature": feature_data,
        "head_to_head": h2h_data,
        "recent_form": {"home": home_form, "away": away_form},
        "injury_suspension": {"home": home_injuries, "away": away_injuries},
        "analysis": analysis_data,
    }


@router.get("/scheduler")
def scheduler_status():
    """查看定时调度器状态"""
    return get_scheduler_info()


@router.put("/scheduler/results-schedule")
def update_results_schedule_api(
    enabled: bool = Query(..., description="是否启用赛果定时采集"),
    hour: int = Query(..., description="小时 0-23", ge=0, le=23),
    minute: int = Query(..., description="分钟 0-59", ge=0, le=59),
):
    """更新赛果定时采集配置"""
    return update_results_schedule(enabled, hour, minute)


@router.get("/scheduler/results-history")
def results_history_api():
    """查看赛果采集历史记录"""
    return {
        "total": len(get_results_history()),
        "records": get_results_history(),
    }


@router.get("/history")
def collection_history_api():
    """查看采集历史记录"""
    return {
        "total": len(get_collection_history()),
        "records": get_collection_history(),
    }


@router.get("/leagues")
async def get_leagues(db: Session = Depends(get_db)):
    """获取已采集的联赛列表"""
    from app.models.team import Match
    from sqlalchemy import distinct
    leagues = db.query(distinct(Match.league)).all()
    return {"leagues": [l[0] for l in leagues if l[0]]}


@router.get("/stats")
async def get_stats(db: Session = Depends(get_db)):
    """获取系统统计数据（首页用）"""
    from app.models.team import Match, Team
    from app.models.odds import Odds, InjurySuspension, HeadToHead, RecentForm
    from sqlalchemy import func as sa_func

    total_matches = db.query(sa_func.count(Match.id)).scalar() or 0
    total_teams = db.query(sa_func.count(Team.id)).scalar() or 0
    total_odds = db.query(sa_func.count(Odds.id)).scalar() or 0
    total_injuries = db.query(sa_func.count(InjurySuspension.id)).scalar() or 0
    total_h2h = db.query(sa_func.count(HeadToHead.id)).scalar() or 0
    total_form = db.query(sa_func.count(RecentForm.id)).scalar() or 0

    from app.models.team import MatchStatus
    scheduled = db.query(sa_func.count(Match.id)).filter(Match.status == MatchStatus.SCHEDULED).scalar() or 0
    finished = db.query(sa_func.count(Match.id)).filter(Match.status == MatchStatus.FINISHED).scalar() or 0

    # 联赛分布
    league_dist = db.query(Match.league, sa_func.count(Match.id)).group_by(Match.league).all()

    # 最近采集的比赛
    from sqlalchemy.orm import joinedload
    recent_matches = db.query(Match).options(
        joinedload(Match.home_team), joinedload(Match.away_team)
    ).order_by(Match.match_time.asc()).limit(5).all()

    return {
        "total_matches": total_matches,
        "total_teams": total_teams,
        "total_odds": total_odds,
        "total_injuries": total_injuries,
        "total_h2h": total_h2h,
        "total_form": total_form,
        "scheduled": scheduled,
        "finished": finished,
        "leagues": [{"name": l, "count": c} for l, c in league_dist if l],
        "upcoming_matches": [
            {
                "id": m.id,
                "league": m.league,
                "home_team": m.home_team.name if m.home_team else "未知",
                "away_team": m.away_team.name if m.away_team else "未知",
                "match_time": m.match_time.isoformat() if m.match_time else None,
            }
            for m in recent_matches
        ],
    }


def _odds_summary(match) -> dict:
    """生成赔率摘要"""
    if not match.odds:
        return {}
    o = match.odds[0]
    return {
        "home_win": o.home_win, "draw": o.draw, "away_win": o.away_win,
        "handicap": o.handicap,
        "handicap_home": o.handicap_home,
        "has_score_odds": bool(o.score_odds),
        "has_total_goals": bool(o.total_goals_odds),
        "has_half_full": bool(o.half_full_odds),
    }


@router.post("/results/update-all-accuracy")
async def update_all_predictions_accuracy(
    db: Session = Depends(get_db),
):
    """更新所有已结束比赛的预测命中标记（不依赖API数据，基于数据库已有比分）"""
    from app.models.team import Match, MatchStatus
    from app.models.prediction import Prediction
    from sqlalchemy import func as sa_func
    
    updated = 0
    skipped = 0
    correct = 0
    incorrect = 0
    results = []
    
    # 获取所有已结束且有比分的比赛
    finished_matches = db.query(Match).options(
        joinedload(Match.home_team),
        joinedload(Match.away_team),
        joinedload(Match.predictions)
    ).filter(
        Match.status == MatchStatus.FINISHED,
        Match.home_score.isnot(None),
        Match.away_score.isnot(None)
    ).all()
    
    for match in finished_matches:
        if not match.predictions:
            skipped += 1
            continue
        
        # 判断实际比赛结果
        if match.home_score > match.away_score:
            actual_result = "home_win"
        elif match.home_score < match.away_score:
            actual_result = "away_win"
        else:
            actual_result = "draw"
        
        # 更新每个预测的命中标记
        for pred in match.predictions:
            if pred.is_correct is not None:
                # 已有标记，跳过
                continue
            
            # 获取预测结果（基于概率最高的选项）
            probs = {
                "home_win": pred.home_win_prob or 0,
                "draw": pred.draw_prob or 0,
                "away_win": pred.away_win_prob or 0,
            }
            predicted_result = max(probs, key=probs.get)
            
            # 判断是否正确
            pred.is_correct = (predicted_result == actual_result)
            
            if pred.is_correct:
                correct += 1
            else:
                incorrect += 1
            updated += 1
        
        results.append({
            "match_id": match.id,
            "teams": f"{match.home_team.name} vs {match.away_team.name}",
            "score": f"{match.home_score}:{match.away_score}",
            "actual": actual_result,
            "predictions_count": len(match.predictions),
        })
    
    db.commit()
    
    total_marked = correct + incorrect
    accuracy = round(correct / total_marked * 100, 2) if total_marked > 0 else 0
    
    return {
        "success": True,
        "summary": {
            "total_matches_processed": len(finished_matches),
            "total_predictions_updated": updated,
            "correct": correct,
            "incorrect": incorrect,
            "accuracy": accuracy,
            "skipped_no_predictions": skipped,
        },
        "results": results,
    }


# ==================== 联赛数据详情（支持字符串match_id） ====================

@router.get("/league-match/{match_id}")
async def get_league_match_detail(match_id: str, db: Session = Depends(get_db)):
    """
    获取league_match表的比赛详情
    支持字符串格式的match_id（如 K1_26787）
    """
    from app.models.league_data_models import LeagueMatch
    import json

    match = db.query(LeagueMatch).filter(LeagueMatch.match_id == match_id).first()

    if not match:
        raise HTTPException(status_code=404, detail="比赛不存在")

    # 获取赔率数据
    odds_data = []
    if match.odds_data:
        try:
            odds_obj = json.loads(match.odds_data) if isinstance(match.odds_data, str) else match.odds_data
            # 支持对象格式 {"ah_initial":..., "ah_final":..., "euro":...}
            if isinstance(odds_obj, dict):
                # 亚盘初盘
                if 'ah_initial' in odds_obj:
                    ah = odds_obj['ah_initial']
                    odds_data.append({
                        "bookmaker": "初盘",
                        "handicap": ah.get('handicap'),
                        "handicap_home": ah.get('home_odds'),
                        "handicap_away": ah.get('away_odds'),
                    })
                # 亚盘终盘
                if 'ah_final' in odds_obj:
                    ah = odds_obj['ah_final']
                    odds_data.append({
                        "bookmaker": "终盘",
                        "handicap": ah.get('handicap'),
                        "handicap_home": ah.get('home_odds'),
                        "handicap_away": ah.get('away_odds'),
                    })
                # 欧赔
                if 'euro' in odds_obj:
                    euro = odds_obj['euro']
                    company = euro.get('company', '')
                    if 'initial' in euro:
                        ei = euro['initial']
                        odds_data.append({
                            "bookmaker": f"初赔",
                            "company": company,
                            "home_win": ei.get('home'),
                            "draw": ei.get('draw'),
                            "away_win": ei.get('away'),
                        })
                    if 'final' in euro:
                        ef = euro['final']
                        odds_data.append({
                            "bookmaker": f"终赔",
                            "company": company,
                            "home_win": ef.get('home'),
                            "draw": ef.get('draw'),
                            "away_win": ef.get('away'),
                        })
            elif isinstance(odds_obj, list):
                for o in odds_obj:
                    odds_data.append({
                        "bookmaker": o.get("bookmaker", ""),
                        "home_win": o.get("home_win"),
                        "draw": o.get("draw"),
                        "away_win": o.get("away_win"),
                        "handicap": o.get("handicap"),
                        "handicap_home": o.get("handicap_home"),
                        "handicap_away": o.get("handicap_away"),
                    })
        except (json.JSONDecodeError, TypeError) as e:
            print(f"赔率解析错误: {e}")
            pass
        
    # 获取历史交锋（两队历史对战）
    head_to_head = []
    h2h_matches = db.query(LeagueMatch).filter(
        LeagueMatch.league_code == match.league_code,
        LeagueMatch.season < match.season,  # 只看当前赛季之前的
        (
            ((LeagueMatch.home_team == match.home_team) & (LeagueMatch.away_team == match.away_team)) |
            ((LeagueMatch.home_team == match.away_team) & (LeagueMatch.away_team == match.home_team))
        ),
        LeagueMatch.home_score.isnot(None),
        LeagueMatch.match_date.isnot(None)
    ).order_by(LeagueMatch.match_date.desc()).limit(10).all()
        
    for m in h2h_matches:
        # 判断结果（前端期望: home/draw/away）
        if m.home_team == match.home_team:
            if m.home_score > m.away_score:
                result = 'home'
            elif m.home_score < m.away_score:
                result = 'away'
            else:
                result = 'draw'
        else:
            if m.home_score > m.away_score:
                result = 'away'
            elif m.home_score < m.away_score:
                result = 'home'
            else:
                result = 'draw'
            
        # 计算总进球
        total_goals = (m.home_score or 0) + (m.away_score or 0)
            
        head_to_head.append({
            "match_date": m.match_date,
            "league": m.league_code,
            "home_team": m.home_team,
            "away_team": m.away_team,
            "full_score": f"{m.home_score}-{m.away_score}",
            "half_score": None,
            "result": result,
            "total_goals": total_goals,
        })
        
    # 获取比赛近况（每队最近6场比赛）
    def get_team_recent_form(team_name: str, limit: int = 6) -> list:
        recent = []
        team_matches = db.query(LeagueMatch).filter(
            LeagueMatch.league_code == match.league_code,
            LeagueMatch.season <= match.season,
            (
                (LeagueMatch.home_team == team_name) |
                (LeagueMatch.away_team == team_name)
            ),
            LeagueMatch.match_id != match.match_id,  # 排除当前比赛
            LeagueMatch.home_score.isnot(None),
            LeagueMatch.match_date.isnot(None)
        ).order_by(LeagueMatch.match_date.desc()).limit(limit * 2).all()  # 多查一些备用
            
        count = 0
        for m in team_matches:
            if count >= limit:
                break
            is_home = m.home_team == team_name
            team_score = m.home_score if is_home else m.away_score
            opp_score = m.away_score if is_home else m.home_score
                
            if team_score is None or opp_score is None:
                continue
                
            if team_score > opp_score:
                result = 'win'
            elif team_score < opp_score:
                result = 'loss'
            else:
                result = 'draw'
                
            recent.append({
                "match_date": m.match_date,
                "league": m.league_code,
                "home_team": m.home_team,
                "away_team": m.away_team,
                "full_score": f"{m.home_score}-{m.away_score}",
                "result": result,
                "is_home": is_home,
            })
            count += 1
            
        return recent
        
    home_form = get_team_recent_form(match.home_team)
    away_form = get_team_recent_form(match.away_team)
        
    return {
        "match": {
            "id": match.id,
            "league": match.league_code,
            "round": match.round_name,
            "season": match.season,
            "home_team": match.home_team,
            "away_team": match.away_team,
            "match_time": match.match_date,
            "status": match.status or "finished",
            "home_score": match.home_score,
            "away_score": match.away_score,
            "external_id": match.match_id,
        },
        "odds": odds_data,
        "feature": None,
        "head_to_head": head_to_head,
        "recent_form": {"home": home_form, "away": away_form},
        "injury_suspension": {"home": [], "away": []},
        "analysis": None,
    }
