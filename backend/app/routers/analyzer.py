"""
联赛分析API - 冷门发现与价值投注分析接口
"""
from typing import Optional
from fastapi import APIRouter, Query
from app.services.analyzer import AnalyzerRegistry, ValueBet, ColdSurprise, OddsTrap

router = APIRouter(prefix="/analyzer", tags=["联赛分析"])


@router.get("/leagues")
def get_available_leagues():
    """获取所有可用的联赛分析器"""
    codes = AnalyzerRegistry.get_all_codes()
    names = AnalyzerRegistry.get_analyzer_names()
    
    result = []
    for code in codes:
        analyzer = AnalyzerRegistry.get(code)
        if analyzer:
            stats = analyzer.get_stats()
            result.append({
                "code": code,
                "name": names.get(code, code),
                "total_matches": stats.get("total_matches", 0),
            })
    
    return {"leagues": result}


@router.get("/{league_code}/stats")
def get_league_stats(league_code: str):
    """获取指定联赛的统计信息"""
    analyzer = AnalyzerRegistry.get(league_code)
    if not analyzer:
        return {"error": f"未找到联赛分析器: {league_code}"}
    
    return analyzer.get_stats()


@router.get("/{league_code}/value-bets")
def get_value_bets(league_code: str):
    """获取指定联赛的价值投注机会"""
    analyzer = AnalyzerRegistry.get(league_code)
    if not analyzer:
        return {"error": f"未找到联赛分析器: {league_code}"}
    
    value_bets = analyzer.analyze_value_bets()
    
    return {
        "league": analyzer.get_name(),
        "count": len(value_bets),
        "bets": [
            {
                "direction": vb.direction,
                "odds": round(vb.odds, 2),
                "actual_prob": round(vb.actual_prob * 100, 1),
                "implied_prob": round(vb.implied_prob * 100, 1),
                "deviation": round(vb.deviation * 100, 1),
                "confidence": vb.confidence,
                "reason": vb.reason,
                "evidence_count": vb.evidence_count,
                "ev_per_unit": round(vb.ev_per_unit * 100, 1),
            }
            for vb in value_bets
        ]
    }


@router.get("/{league_code}/cold-surprises")
def get_cold_surprises(league_code: str):
    """获取指定联赛的冷门规律"""
    analyzer = AnalyzerRegistry.get(league_code)
    if not analyzer:
        return {"error": f"未找到联赛分析器: {league_code}"}
    
    cold_surprises = analyzer.detect_cold_surprises()
    
    return {
        "league": analyzer.get_name(),
        "count": len(cold_surprises),
        "surprises": [
            {
                "direction": cs.direction,
                "expected_winner": cs.expected_winner,
                "upset_rate": round(cs.upset_rate * 100, 1),
                "confidence": cs.confidence,
                "reason": cs.reason,
                "evidence_count": cs.evidence_count,
            }
            for cs in cold_surprises
        ]
    }


@router.get("/{league_code}/traps")
def get_traps(league_code: str):
    """获取指定联赛的赔率陷阱"""
    analyzer = AnalyzerRegistry.get(league_code)
    if not analyzer:
        return {"error": f"未找到联赛分析器: {league_code}"}
    
    traps = analyzer.detect_traps()
    
    return {
        "league": analyzer.get_name(),
        "count": len(traps),
        "traps": [
            {
                "direction": t.direction,
                "odds": round(t.odds, 2),
                "implied_prob": round(t.implied_prob * 100, 1),
                "actual_rate": round(t.actual_rate * 100, 1),
                "trap_strength": round(t.trap_strength, 2),
                "warning": t.warning,
            }
            for t in traps
        ]
    }


@router.get("/{league_code}/full-analysis")
def get_full_analysis(league_code: str):
    """获取指定联赛的完整分析报告"""
    analyzer = AnalyzerRegistry.get(league_code)
    if not analyzer:
        return {"error": f"未找到联赛分析器: {league_code}"}
    
    stats = analyzer.get_stats()
    value_bets = analyzer.analyze_value_bets()
    cold_surprises = analyzer.detect_cold_surprises()
    traps = analyzer.detect_traps()
    
    return {
        "league": analyzer.get_name(),
        "league_code": league_code,
        "stats": stats,
        "value_bets": [
            {
                "direction": vb.direction,
                "odds": round(vb.odds, 2),
                "actual_prob": round(vb.actual_prob * 100, 1),
                "implied_prob": round(vb.implied_prob * 100, 1),
                "deviation": round(vb.deviation * 100, 1),
                "confidence": vb.confidence,
                "reason": vb.reason,
                "ev_per_unit": round(vb.ev_per_unit * 100, 1),
            }
            for vb in value_bets
        ],
        "cold_surprises": [
            {
                "direction": cs.direction,
                "upset_rate": round(cs.upset_rate * 100, 1),
                "confidence": cs.confidence,
                "reason": cs.reason,
            }
            for cs in cold_surprises
        ],
        "traps": [
            {
                "direction": t.direction,
                "warning": t.warning,
                "trap_strength": round(t.trap_strength, 2),
            }
            for t in traps
        ],
        "summary": _generate_summary(league_code, stats, value_bets, cold_surprises, traps),
    }


def _generate_summary(league: str, stats: dict, value_bets: list, 
                     cold_surprises: list, traps: list) -> dict:
    """生成分析摘要"""
    summary = {
        "total_matches": stats.get("total_matches", 0),
        "home_win_rate": round(stats.get("home_win_rate", 0), 1),
        "draw_rate": round(stats.get("draw_rate", 0), 1),
        "away_win_rate": round(stats.get("away_win_rate", 0), 1),
        "has_value_bets": len(value_bets) > 0,
        "has_cold_surprises": len(cold_surprises) > 0,
        "has_traps": len(traps) > 0,
    }
    
    # 推荐投注方向
    recommendations = []
    for vb in value_bets:
        if vb.confidence == "high" and vb.ev_per_unit > 0.05:
            recommendations.append({
                "direction": vb.direction,
                "odds": round(vb.odds, 2),
                "ev": round(vb.ev_per_unit * 100, 1),
                "reason": vb.reason[:50] + "..." if len(vb.reason) > 50 else vb.reason,
            })
    
    summary["recommendations"] = recommendations[:3]  # 最多3条
    
    return summary
