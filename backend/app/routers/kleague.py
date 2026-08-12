"""
K联赛预测系统 API路由
提供六维分析框架的完整API接口
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from pydantic import BaseModel, Field

from ..database import get_db
from ..services.kleague.kleague_predictor import KLeaguePredictor
from ..services.kleague.league_params import get_league_params, LEAGUE_PARAMS_MAP
from ..services.kleague.dc_poisson import DixonColesModel, predict_match
from ..services.kleague.handicap_engine import quick_handicap_analysis

router = APIRouter(prefix="/kleague", tags=["K联赛预测"])


# ============================================
# 请求/响应模型
# ============================================

class MatchPredictionRequest(BaseModel):
    """比赛预测请求"""
    home_team: str = Field(..., description="主队名称")
    away_team: str = Field(..., description="客队名称")
    match_date: str = Field(..., description="比赛日期 YYYY-MM-DD")
    league: str = Field(default="K1", description="联赛代码")
    match_id: Optional[int] = Field(default=None, description="比赛ID")
    
    # 可选赔率数据
    home_odds: Optional[float] = Field(default=None, description="主胜赔率")
    draw_odds: Optional[float] = Field(default=None, description="平局赔率")
    away_odds: Optional[float] = Field(default=None, description="客胜赔率")
    handicap_home_odds: Optional[float] = Field(default=None, description="让球主胜赔率")
    handicap_away_odds: Optional[float] = Field(default=None, description="让球客胜赔率")
    handicap_value: Optional[float] = Field(default=None, description="让球盘口")
    over_odds: Optional[float] = Field(default=None, description="大球赔率")
    under_odds: Optional[float] = Field(default=None, description="小球赔率")
    ou_line: Optional[float] = Field(default=2.5, description="大小球盘口")


class DCPoissonRequest(BaseModel):
    """Dixon-Coles泊松模型请求"""
    lambda_home: float = Field(..., ge=0.1, le=3.5, description="主队预期进球λ")
    lambda_away: float = Field(..., ge=0.1, le=3.0, description="客队预期进球λ")
    rho: Optional[float] = Field(default=None, description="DC修正系数（默认使用联赛参数）")
    league: str = Field(default="K1", description="联赛代码")


class HandicapRequest(BaseModel):
    """让球分析请求"""
    handicap_home_odds: float = Field(..., gt=0, description="让球主胜赔率")
    handicap_away_odds: float = Field(..., gt=0, description="让球客胜赔率")
    league: str = Field(default="K1", description="联赛代码")
    handicap_value: Optional[float] = Field(default=-1.0, description="让球盘口")


class ValueBetRequest(BaseModel):
    """价值投注检测请求"""
    prediction_prob: float = Field(..., ge=0, le=1, description="预测概率")
    odds: float = Field(..., gt=1, description="赔率")


# ============================================
# API端点
# ============================================

@router.get("/leagues")
async def get_supported_leagues():
    """获取支持的联赛列表"""
    leagues = []
    seen = set()
    for code, params in LEAGUE_PARAMS_MAP.items():
        if params.league_code not in seen:
            seen.add(params.league_code)
            leagues.append({
                'code': params.league_code,
                'name': params.league_name,
                'avg_goals': params.avg_goals_league,
                'over_rate': params.actual_over_rate,
                'dc_rho': params.dc_rho,
            })
    return {"leagues": leagues}


@router.get("/params/{league_code}")
async def get_league_parameters(league_code: str):
    """获取联赛详细参数"""
    params = get_league_params(league_code)
    return {
        'league_code': params.league_code,
        'league_name': params.league_name,
        'avg_goals': params.avg_goals_league,
        'over_rate': params.actual_over_rate,
        'poisson_lambda_cap': params.poisson_lambda_cap,
        'elo_home_bias': params.elo_home_bias,
        'dc_rho': params.dc_rho,
        'draw_delta': params.draw_delta,
        'vr_threshold_dir': params.vr_threshold_dir,
        'vr_threshold_ou': [params.vr_threshold_ou_lo, params.vr_threshold_ou_hi],
        'btts_threshold': params.btts_threshold,
        'handicap_thresholds': {
            'win': params.handicap_oh_oa_win,
            'loss': params.handicap_oh_oa_loss,
            'high_confidence': params.handicap_oh_oa_high,
        },
    }


@router.post("/predict")
async def predict_match_full(request: MatchPredictionRequest, db: Session = Depends(get_db)):
    """
    完整比赛预测 - 六维分析
    
    返回D-G-H-F-S-X六维分析结果：
    - D: 胜平负方向 + 价值偏差
    - G: 大小球/总进球 + 4模型集成（如有历史数据）
    - H: 让球赔率比法分析
    - F: 半全场组合分析
    - S: DC修正泊松比分预测 + BTTS
    - X: 六项一致性校验 + 综合置信度
    """
    predictor = KLeaguePredictor(request.league)
    
    match_data = {
        'match_id': request.match_id or 0,
        'home_team': request.home_team,
        'away_team': request.away_team,
        'match_date': request.match_date,
        'league': request.league,
    }
    
    odds_data = None
    if request.home_odds:
        odds_data = {
            'home_odds': request.home_odds,
            'draw_odds': request.draw_odds,
            'away_odds': request.away_odds,
            'handicap_home_odds': request.handicap_home_odds,
            'handicap_away_odds': request.handicap_away_odds,
            'handicap_value': request.handicap_value,
            'over_odds': request.over_odds,
            'under_odds': request.under_odds,
            'ou_line': request.ou_line,
        }
    
    result = predictor.predict_full_match(match_data, odds_data)
    return result


@router.post("/dc-poisson")
async def dc_poisson_analysis(request: DCPoissonRequest):
    """
    Dixon-Coles修正泊松模型分析
    
    输入预期进球λ，返回完整概率分析：
    - 胜平负概率
    - 大小球概率
    - BTTS概率
    - Top5比分
    - 半场结果
    - 半全场组合
    - 总进球区间
    """
    params = get_league_params(request.league)
    rho = request.rho if request.rho is not None else params.dc_rho
    
    result = predict_match(request.lambda_home, request.lambda_away, rho)
    
    # 添加联赛参数信息
    result['league'] = {
        'code': params.league_code,
        'name': params.league_name,
        'dc_rho': rho,
    }
    
    return result


@router.post("/handicap")
async def handicap_analysis(request: HandicapRequest):
    """
    让球赔率比法分析
    
    基于3635场回测数据：
    - 让胜：oh/oa ≤ 0.29 → 38.3%准确率
    - 让负：oh/oa ≥ 1.91 → 86.8%准确率
    - 让负高置信：oh/oa ≥ 2.61 → 89.6%准确率
    """
    result = quick_handicap_analysis(
        request.handicap_home_odds,
        request.handicap_away_odds,
        request.league
    )
    return result


@router.post("/value-bet")
async def detect_value_bet(request: ValueBetRequest):
    """
    价值投注检测
    
    计算期望值和优势百分比
    """
    if request.odds <= 1:
        raise HTTPException(status_code=400, detail="赔率必须大于1")
    
    ev = request.prediction_prob * request.odds - 1
    implied_prob = 1 / request.odds
    edge = request.prediction_prob - implied_prob
    
    return {
        'prediction_prob': request.prediction_prob,
        'odds': request.odds,
        'implied_prob': round(implied_prob * 100, 2),
        'expected_value': round(ev * 100, 2),
        'edge': round(edge * 100, 2),
        'is_value': ev > 0 and edge > 0.05,
        'recommendation': '价值投注' if (ev > 0 and edge > 0.05) else '非价值投注',
    }


@router.get("/score-matrix")
async def get_score_matrix(
    lambda_home: float = Query(..., ge=0.1, le=3.5, description="主队预期进球λ"),
    lambda_away: float = Query(..., ge=0.1, le=3.0, description="客队预期进球λ"),
    league: str = Query(default="K1", description="联赛代码"),
    max_goals: int = Query(default=7, ge=3, le=10, description="最大进球数"),
):
    """
    获取比分概率矩阵
    
    返回主队进球×客队进球的概率矩阵
    """
    params = get_league_params(league)
    model = DixonColesModel(rho=params.dc_rho)
    
    matrix = model.predict_score_matrix(lambda_home, lambda_away, max_goals)
    
    # 转换为可序列化格式
    result = []
    for i in range(max_goals + 1):
        row = []
        for j in range(max_goals + 1):
            row.append(round(float(matrix[i][j]), 4))
        result.append(row)
    
    return {
        'matrix': result,
        'home_goals_range': list(range(max_goals + 1)),
        'away_goals_range': list(range(max_goals + 1)),
        'lambda_home': lambda_home,
        'lambda_away': lambda_away,
        'dc_rho': params.dc_rho,
    }


@router.get("/half-full-time")
async def get_half_full_time_probs(
    lambda_home: float = Query(..., ge=0.1, le=3.5, description="主队预期进球λ"),
    lambda_away: float = Query(..., ge=0.1, le=3.0, description="客队预期进球λ"),
    league: str = Query(default="K1", description="联赛代码"),
):
    """
    获取半全场组合概率
    
    返回9种半全场组合（HH/HD/HA/DH/DD/DA/AH/AD/AA）的概率
    """
    params = get_league_params(league)
    model = DixonColesModel(rho=params.dc_rho)
    
    htft = model.predict_half_full_time(lambda_home, lambda_away)
    
    # 按概率排序
    sorted_htft = sorted(htft.items(), key=lambda x: x[1], reverse=True)
    
    return {
        'half_full_time': htft,
        'ranked': [{'组合': k, '概率': round(v * 100, 2)} for k, v in sorted_htft],
        'recommended': sorted_htft[0][0],
        'lambda_home': lambda_home,
        'lambda_away': lambda_away,
    }


@router.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "module": "K联赛预测系统",
        "version": "1.0.0",
        "features": [
            "Dixon-Coles修正泊松模型",
            "大小球4模型集成",
            "让球赔率比法分析",
            "六维分析框架 (D-G-H-F-S-X)",
        ],
    }
