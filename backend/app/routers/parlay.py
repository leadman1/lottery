"""
自动组单API路由
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime

from app.services.auto_parlay import (
    AutoParlayService, 
    ParlayConfig, 
    get_auto_parlay_service
)
from app.services.prediction_engine import PredictionEngine

router = APIRouter(prefix="/parlay", tags=["组单"])


class ParlayConfigRequest(BaseModel):
    """组单配置请求"""
    min_confidence: float = 0.50
    min_prob_diff: float = 0.08
    min_value_deviation: float = 0.03
    min_cold_surprise_rate: float = 0.20
    leagues: List[str] = []
    exclude_leagues: List[str] = []
    odds_min: float = 1.30
    odds_max: float = 15.0
    min_parlay_count: int = 2
    max_parlay_count: int = 5
    prefer_value_bets: bool = True
    prefer_cold_surprises: bool = False
    exclude_same_league: bool = True
    exclude_same_time: bool = True
    sort_by: str = "confidence"


class ParlayGenerateRequest(BaseModel):
    """组单生成请求"""
    config: ParlayConfigRequest
    predictions: Optional[List[Dict[str, Any]]] = None  # 直接传入预测结果
    date: Optional[str] = None  # 或指定日期获取当日预测


@router.get("/config")
async def get_config():
    """获取当前组单配置"""
    service = get_auto_parlay_service()
    return service.config.to_dict()


@router.post("/config")
async def update_config(config: ParlayConfigRequest):
    """更新组单配置"""
    service = get_auto_parlay_service()
    new_config = ParlayConfig(
        min_confidence=config.min_confidence,
        min_prob_diff=config.min_prob_diff,
        min_value_deviation=config.min_value_deviation,
        min_cold_surprise_rate=config.min_cold_surprise_rate,
        leagues=config.leagues,
        exclude_leagues=config.exclude_leagues,
        odds_min=config.odds_min,
        odds_max=config.odds_max,
        min_parlay_count=config.min_parlay_count,
        max_parlay_count=config.max_parlay_count,
        prefer_value_bets=config.prefer_value_bets,
        prefer_cold_surprises=config.prefer_cold_surprises,
        exclude_same_league=config.exclude_same_league,
        exclude_same_time=config.exclude_same_time,
        sort_by=config.sort_by,
    )
    service.set_config(new_config)
    return {"message": "配置已更新", "config": new_config.to_dict()}


@router.post("/generate")
async def generate_parlays(request: ParlayGenerateRequest):
    """生成2串1组合"""
    try:
        service = get_auto_parlay_service()
        
        # 更新配置
        new_config = ParlayConfig(
            min_confidence=request.config.min_confidence,
            min_prob_diff=request.config.min_prob_diff,
            min_value_deviation=request.config.min_value_deviation,
            min_cold_surprise_rate=request.config.min_cold_surprise_rate,
            leagues=request.config.leagues,
            exclude_leagues=request.config.exclude_leagues,
            odds_min=request.config.odds_min,
            odds_max=request.config.odds_max,
            min_parlay_count=request.config.min_parlay_count,
            max_parlay_count=request.config.max_parlay_count,
            prefer_value_bets=request.config.prefer_value_bets,
            prefer_cold_surprises=request.config.prefer_cold_surprises,
            exclude_same_league=request.config.exclude_same_league,
            exclude_same_time=request.config.exclude_same_time,
            sort_by=request.config.sort_by,
        )
        service.set_config(new_config)
        
        predictions = request.predictions
        
        if not predictions:
            return {
                "message": "没有符合条件的比赛",
                "candidates_count": 0,
                "combos_count": 0,
                "combos": [],
            }
        
        result = service.process_predictions(predictions)
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"组单生成失败: {str(e)}")


@router.get("/from-predictions")
async def generate_from_predictions(
    date: str = Query(None, description="日期，格式YYYY-MM-DD"),
    league: str = Query(None, description="联赛代码"),
    min_confidence: float = Query(0.50, description="最低置信度"),
    min_prob_diff: float = Query(0.08, description="最小概率差"),
    prefer_value_bets: bool = Query(True, description="优先价值投注"),
    exclude_same_league: bool = Query(True, description="排除同联赛"),
):
    """从当日预测生成组单（便捷接口）"""
    service = get_auto_parlay_service()
    
    # 设置配置
    config = ParlayConfig(
        min_confidence=min_confidence,
        min_prob_diff=min_prob_diff,
        prefer_value_bets=prefer_value_bets,
        exclude_same_league=exclude_same_league,
    )
    service.set_config(config)
    
    # 获取预测数据
    try:
        engine = PredictionEngine()
        predictions = engine.get_daily_predictions(date)
        
        # 过滤联赛
        if league:
            predictions = [p for p in predictions if p.get("league") == league]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取预测数据失败: {str(e)}")
    
    if not predictions:
        return {
            "message": "没有符合条件的比赛",
            "candidates_count": 0,
            "combos_count": 0,
            "combos": [],
        }
    
    result = service.process_predictions(predictions)
    return result


@router.get("/presets")
async def get_presets():
    """获取预设配置"""
    return {
        "presets": [
            {
                "name": "保守型",
                "description": "高置信度，低赔率组合",
                "config": {
                    "min_confidence": 0.60,
                    "min_prob_diff": 0.12,
                    "odds_min": 1.50,
                    "odds_max": 5.0,
                    "max_parlay_count": 3,
                    "prefer_value_bets": True,
                }
            },
            {
                "name": "平衡型",
                "description": "中等置信度，多样化组合",
                "config": {
                    "min_confidence": 0.50,
                    "min_prob_diff": 0.08,
                    "odds_min": 1.30,
                    "odds_max": 10.0,
                    "max_parlay_count": 5,
                    "prefer_value_bets": True,
                }
            },
            {
                "name": "激进型",
                "description": "包含价值投注和高赔率组合",
                "config": {
                    "min_confidence": 0.35,
                    "min_prob_diff": 0.03,
                    "odds_min": 1.20,
                    "odds_max": 15.0,
                    "max_parlay_count": 10,
                    "prefer_value_bets": True,
                    "prefer_cold_surprises": True,
                }
            },
        ]
    }
