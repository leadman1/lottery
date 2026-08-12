"""联赛参数配置API路由"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel

import json

from app.database import get_db
from app.models.league_config import LeagueConfig
from app.services.prediction_league_params import (
    PREDICT_PARAMS_MAP, DEFAULT_PREDICT_PARAMS, PredictionLeagueParams, invalidate_cache
)
from app.services.okooo_scraper import (
    fetch_league_feature, calibrate_and_format, OKOOO_LEAGUE_MAP, parse_pasted_text
)

router = APIRouter(prefix="/league-config", tags=["联赛参数配置"])


class LeagueConfigResponse(BaseModel):
    """联赛参数响应"""
    id: int = None
    league_code: str
    league_name: str
    # 因子权重
    weight_elo: float
    weight_odds: float
    weight_form: float
    weight_h2h: float
    weight_injury: float
    weight_league: float
    # 主场优势
    home_advantage: float
    home_win_baseline: float
    away_win_baseline: float
    draw_baseline: float
    # 平局修正
    draw_delta: float
    draw_max: float
    draw_min: float
    # 置信度门禁
    confidence_threshold: float
    min_prob_diff: float
    strong_recommend_threshold: float
    # 价值发现
    discovery_threshold: float
    value_odds_min: float
    value_odds_max: float
    # 泊松参数
    poisson_lambda_cap: float
    poisson_home_boost: float
    # 近况参数
    form_window: int
    form_decay: float
    form_away_discount: float
    # 冷门发现规则
    value_bet_rules: list = []
    cold_surprise_rules: list = []
    trap_rules: list = []
    enable_cold_surprise: bool = True
    enable_value_bet: bool = True
    enable_trap_detection: bool = True
    # 元数据
    is_custom: int = 0
    source: str = "preset"  # preset=代码预设, db=数据库自定义


class LeagueConfigUpdate(BaseModel):
    """联赛参数更新请求"""
    league_name: str = None
    weight_elo: float = None
    weight_odds: float = None
    weight_form: float = None
    weight_h2h: float = None
    weight_injury: float = None
    weight_league: float = None
    home_advantage: float = None
    home_win_baseline: float = None
    away_win_baseline: float = None
    draw_baseline: float = None
    draw_delta: float = None
    draw_max: float = None
    draw_min: float = None
    confidence_threshold: float = None
    min_prob_diff: float = None
    strong_recommend_threshold: float = None
    discovery_threshold: float = None
    value_odds_min: float = None
    value_odds_max: float = None
    poisson_lambda_cap: float = None
    poisson_home_boost: float = None
    form_window: int = None
    form_decay: float = None
    form_away_discount: float = None
    # 冷门发现规则
    value_bet_rules: list = None
    cold_surprise_rules: list = None
    trap_rules: list = None
    enable_cold_surprise: bool = None
    enable_value_bet: bool = None
    enable_trap_detection: bool = None


def params_to_response(params: PredictionLeagueParams, source="preset", db_id=None, is_custom=0) -> dict:
    """将参数对象转为响应字典"""
    return {
        "id": db_id,
        "league_code": params.league_code,
        "league_name": params.league_name,
        "weight_elo": params.weight_elo,
        "weight_market": params.weight_market,  # 市场赔率权重
        "weight_poisson": params.weight_poisson,  # 泊松权重
        "weight_form": getattr(params, 'weight_form', 0.0),
        "weight_h2h": getattr(params, 'weight_h2h', 0.0),
        "weight_injury": getattr(params, 'weight_injury', 0.0),
        "weight_league": getattr(params, 'weight_league', 0.0),
        "home_advantage": params.home_advantage,
        "home_win_baseline": params.home_win_baseline,
        "away_win_baseline": params.away_win_baseline,
        "draw_baseline": params.draw_baseline,
        "draw_delta": params.draw_delta,
        "draw_max": params.draw_max,
        "draw_min": params.draw_min,
        "confidence_threshold": params.confidence_threshold,
        "min_prob_diff": params.min_prob_diff,
        "strong_recommend_threshold": params.strong_recommend_threshold,
        "discovery_threshold": params.discovery_threshold,
        "value_odds_min": params.value_odds_min,
        "value_odds_max": params.value_odds_max,
        "poisson_lambda_cap": params.poisson_lambda_cap,
        "poisson_home_boost": params.poisson_home_boost,
        "form_window": params.form_window,
        "form_decay": params.form_decay,
        "form_away_discount": params.form_away_discount,
        # 冷门发现规则
        "value_bet_rules": params.get_value_bet_rules_json(),
        "cold_surprise_rules": params.get_cold_surprise_rules_json(),
        "trap_rules": params.get_trap_rules_json(),
        "enable_cold_surprise": params.enable_cold_surprise,
        "enable_value_bet": params.enable_value_bet,
        "enable_trap_detection": params.enable_trap_detection,
        "is_custom": is_custom,
        "source": source,
    }


@router.get("/list")
def get_all_league_configs(db: Session = Depends(get_db)):
    """获取所有联赛参数配置（代码预设 + 数据库自定义合并）"""
    # 1. 从数据库获取自定义配置
    db_configs = db.query(LeagueConfig).all()
    db_map = {c.league_code: c for c in db_configs}
    
    # 2. 收集所有已知的联赛代码（预设 + 数据库）
    all_codes = set(PREDICT_PARAMS_MAP.keys()) | set(db_map.keys())
    
    # 3. 去重：按联赛代码分组（只取唯一的联赛，不重复显示别名）
    seen_leagues = {}  # league_code -> params
    unique_results = []
    
    # 先处理数据库中的自定义配置（优先）
    for code, config in db_map.items():
        if code not in seen_leagues:
            seen_leagues[code] = True
            unique_results.append({
                "id": config.id,
                "league_code": config.league_code,
                "league_name": config.league_name,
                "weight_elo": config.weight_elo,
                "weight_odds": config.weight_odds,
                "weight_form": config.weight_form,
                "weight_h2h": config.weight_h2h,
                "weight_injury": config.weight_injury,
                "weight_league": config.weight_league,
                "home_advantage": config.home_advantage,
                "home_win_baseline": config.home_win_baseline,
                "away_win_baseline": config.away_win_baseline,
                "draw_baseline": config.draw_baseline,
                "draw_delta": config.draw_delta,
                "draw_max": config.draw_max,
                "draw_min": config.draw_min,
                "confidence_threshold": config.confidence_threshold,
                "min_prob_diff": config.min_prob_diff,
                "strong_recommend_threshold": config.strong_recommend_threshold,
                "discovery_threshold": config.discovery_threshold,
                "value_odds_min": config.value_odds_min,
                "value_odds_max": config.value_odds_max,
                "poisson_lambda_cap": config.poisson_lambda_cap,
                "poisson_home_boost": config.poisson_home_boost,
                "form_window": config.form_window,
                "form_decay": config.form_decay,
                "form_away_discount": config.form_away_discount,
                "is_custom": config.is_custom,
                "source": "db",
            })
    
    # 再处理代码预设（排除已有数据库配置的）
    # 只取每个联赛的主代码（避免别名重复）
    PRIMARY_CODES = ["K1", "K2", "SWE", "EPL", "LALIGA", "BUNDESLIGA", 
                     "SERIEA", "LIGUE1", "NOR", "FIN", "BRA", "DEFAULT"]
    
    for code in PRIMARY_CODES:
        if code not in seen_leagues and code in PREDICT_PARAMS_MAP:
            seen_leagues[code] = True
            params = PREDICT_PARAMS_MAP[code]
            unique_results.append(params_to_response(params, source="preset"))
    
    # 添加默认参数
    if "DEFAULT" not in seen_leagues:
        unique_results.append(params_to_response(DEFAULT_PREDICT_PARAMS, source="preset"))
    
    return {"total": len(unique_results), "configs": unique_results}


@router.get("/{league_code}")
def get_league_config(league_code: str, db: Session = Depends(get_db)):
    """获取指定联赛的参数配置"""
    # 优先从数据库获取
    config = db.query(LeagueConfig).filter(
        LeagueConfig.league_code == league_code.upper()
    ).first()
    
    if config:
        return {
            "id": config.id,
            "league_code": config.league_code,
            "league_name": config.league_name,
            "weight_elo": config.weight_elo,
            "weight_odds": config.weight_odds,
            "weight_form": config.weight_form,
            "weight_h2h": config.weight_h2h,
            "weight_injury": config.weight_injury,
            "weight_league": config.weight_league,
            "home_advantage": config.home_advantage,
            "home_win_baseline": config.home_win_baseline,
            "away_win_baseline": config.away_win_baseline,
            "draw_baseline": config.draw_baseline,
            "draw_delta": config.draw_delta,
            "draw_max": config.draw_max,
            "draw_min": config.draw_min,
            "confidence_threshold": config.confidence_threshold,
            "min_prob_diff": config.min_prob_diff,
            "strong_recommend_threshold": config.strong_recommend_threshold,
            "discovery_threshold": config.discovery_threshold,
            "value_odds_min": config.value_odds_min,
            "value_odds_max": config.value_odds_max,
            "poisson_lambda_cap": config.poisson_lambda_cap,
            "poisson_home_boost": config.poisson_home_boost,
            "form_window": config.form_window,
            "form_decay": config.form_decay,
            "form_away_discount": config.form_away_discount,
            # 冷门发现规则
            "value_bet_rules": config.get_value_bet_rules(),
            "cold_surprise_rules": config.get_cold_surprise_rules(),
            "trap_rules": config.get_trap_rules(),
            "enable_cold_surprise": bool(config.enable_cold_surprise),
            "enable_value_bet": bool(config.enable_value_bet),
            "enable_trap_detection": bool(config.enable_trap_detection),
            "is_custom": config.is_custom,
            "source": "db",
        }
    
    # 从代码预设获取
    params = PREDICT_PARAMS_MAP.get(league_code.upper())
    if params:
        return params_to_response(params, source="preset")
    
    raise HTTPException(status_code=404, detail=f"联赛 {league_code} 不存在")


@router.put("/{league_code}")
def update_league_config(league_code: str, data: LeagueConfigUpdate, db: Session = Depends(get_db)):
    """更新联赛参数配置（保存到数据库）"""
    league_code = league_code.upper()
    
    # 查找或创建数据库记录
    config = db.query(LeagueConfig).filter(
        LeagueConfig.league_code == league_code
    ).first()
    
    if not config:
        # 从代码预设获取默认值创建新记录
        preset = PREDICT_PARAMS_MAP.get(league_code, DEFAULT_PREDICT_PARAMS)
        config = LeagueConfig(
            league_code=league_code,
            league_name=preset.league_name,
            weight_elo=preset.weight_elo,
            weight_odds=preset.weight_odds,
            weight_form=preset.weight_form,
            weight_h2h=preset.weight_h2h,
            weight_injury=preset.weight_injury,
            weight_league=preset.weight_league,
            home_advantage=preset.home_advantage,
            home_win_baseline=preset.home_win_baseline,
            away_win_baseline=preset.away_win_baseline,
            draw_baseline=preset.draw_baseline,
            draw_delta=preset.draw_delta,
            draw_max=preset.draw_max,
            draw_min=preset.draw_min,
            confidence_threshold=preset.confidence_threshold,
            min_prob_diff=preset.min_prob_diff,
            strong_recommend_threshold=preset.strong_recommend_threshold,
            discovery_threshold=preset.discovery_threshold,
            value_odds_min=preset.value_odds_min,
            value_odds_max=preset.value_odds_max,
            poisson_lambda_cap=preset.poisson_lambda_cap,
            poisson_home_boost=preset.poisson_home_boost,
            form_window=preset.form_window,
            form_decay=preset.form_decay,
            form_away_discount=preset.form_away_discount,
            is_custom=1,
        )
        db.add(config)
    
    # 更新传入的字段（处理规则JSON）
    update_data = data.dict(exclude_unset=True, exclude_none=True)
    for key, value in update_data.items():
        if hasattr(config, key):
            # 规则字段需要转为JSON存储
            if key in ['value_bet_rules', 'cold_surprise_rules', 'trap_rules']:
                if isinstance(value, list):
                    value = json.dumps(value)
            setattr(config, key, value)
    
    config.is_custom = 1
    db.commit()
    db.refresh(config)
    
    # 清除参数缓存，使新配置立即生效
    invalidate_cache()
    
    return {"success": True, "message": f"联赛 {league_code} 参数已保存", "league_code": league_code}


@router.post("/{league_code}/reset")
def reset_league_config(league_code: str, db: Session = Depends(get_db)):
    """重置联赛参数为代码预设值"""
    league_code = league_code.upper()
    
    # 删除数据库自定义记录
    config = db.query(LeagueConfig).filter(
        LeagueConfig.league_code == league_code
    ).first()
    
    if config:
        db.delete(config)
        db.commit()
    
    # 清除参数缓存
    invalidate_cache()
    
    # 返回预设值
    preset = PREDICT_PARAMS_MAP.get(league_code, DEFAULT_PREDICT_PARAMS)
    return {
        "success": True,
        "message": f"联赛 {league_code} 已重置为预设值",
        "config": params_to_response(preset, source="preset"),
    }


@router.post("/new")
def create_league_config(league_code: str, league_name: str, db: Session = Depends(get_db)):
    """创建新的联赛参数配置"""
    league_code = league_code.upper()
    
    # 检查是否已存在
    existing = db.query(LeagueConfig).filter(
        LeagueConfig.league_code == league_code
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"联赛 {league_code} 已存在")
    
    # 使用默认参数创建
    config = LeagueConfig(
        league_code=league_code,
        league_name=league_name,
        weight_elo=DEFAULT_PREDICT_PARAMS.weight_elo,
        weight_odds=DEFAULT_PREDICT_PARAMS.weight_odds,
        weight_form=DEFAULT_PREDICT_PARAMS.weight_form,
        weight_h2h=DEFAULT_PREDICT_PARAMS.weight_h2h,
        weight_injury=DEFAULT_PREDICT_PARAMS.weight_injury,
        weight_league=DEFAULT_PREDICT_PARAMS.weight_league,
        home_advantage=DEFAULT_PREDICT_PARAMS.home_advantage,
        home_win_baseline=DEFAULT_PREDICT_PARAMS.home_win_baseline,
        away_win_baseline=DEFAULT_PREDICT_PARAMS.away_win_baseline,
        draw_baseline=DEFAULT_PREDICT_PARAMS.draw_baseline,
        draw_delta=DEFAULT_PREDICT_PARAMS.draw_delta,
        draw_max=DEFAULT_PREDICT_PARAMS.draw_max,
        draw_min=DEFAULT_PREDICT_PARAMS.draw_min,
        confidence_threshold=DEFAULT_PREDICT_PARAMS.confidence_threshold,
        min_prob_diff=DEFAULT_PREDICT_PARAMS.min_prob_diff,
        strong_recommend_threshold=DEFAULT_PREDICT_PARAMS.strong_recommend_threshold,
        discovery_threshold=DEFAULT_PREDICT_PARAMS.discovery_threshold,
        value_odds_min=DEFAULT_PREDICT_PARAMS.value_odds_min,
        value_odds_max=DEFAULT_PREDICT_PARAMS.value_odds_max,
        poisson_lambda_cap=DEFAULT_PREDICT_PARAMS.poisson_lambda_cap,
        poisson_home_boost=DEFAULT_PREDICT_PARAMS.poisson_home_boost,
        form_window=DEFAULT_PREDICT_PARAMS.form_window,
        form_decay=DEFAULT_PREDICT_PARAMS.form_decay,
        form_away_discount=DEFAULT_PREDICT_PARAMS.form_away_discount,
        is_custom=1,
    )
    db.add(config)
    db.commit()
    db.refresh(config)
    
    return {"success": True, "message": f"联赛 {league_name} 创建成功", "id": config.id}


# ============================================================
# 澳客网数据校准
# ============================================================

@router.get("/okooo/leagues")
def get_okooo_leagues():
    """获取支持澳客网校准的联赛列表"""
    leagues = []
    for code, info in OKOOO_LEAGUE_MAP.items():
        leagues.append({
            "code": code,
            "name": info["name"],
            "league_id": info["league_id"],
        })
    return {"leagues": leagues}


@router.post("/okooo/calibrate/{league_code}")
def okooo_calibrate(
    league_code: str,
    season_id: str = None,
    auto_save: bool = False,
    db: Session = Depends(get_db),
):
    """
    从澳客网采集数据并校准联赛参数
    
    - league_code: 联赛代码 (K1, K2, SWE等)
    - season_id: 赛季ID（可选，不传则自动获取最新）
    - auto_save: 是否自动保存到数据库
    """
    league_code = league_code.upper()
    
    # 1. 采集数据
    stats = fetch_league_feature(league_code, season_id)
    if not stats:
        raise HTTPException(status_code=400, detail=f"无法从澳客网采集 {league_code} 数据，请检查联赛代码或网络")
    
    # 2. 校准参数
    result = calibrate_and_format(stats)
    
    if not result.get("success"):
        return result
    
    # 3. 如果auto_save，直接保存到数据库
    if auto_save and result.get("calibrated"):
        calibrated = result["calibrated"]
        
        # 查找或创建配置记录
        config = db.query(LeagueConfig).filter(
            LeagueConfig.league_code == league_code
        ).first()
        
        if not config:
            # 基于预设创建新记录
            preset = PREDICT_PARAMS_MAP.get(league_code, DEFAULT_PREDICT_PARAMS)
            config = LeagueConfig(
                league_code=league_code,
                league_name=preset.league_name,
                weight_elo=preset.weight_elo,
                weight_odds=preset.weight_odds,
                weight_form=preset.weight_form,
                weight_h2h=preset.weight_h2h,
                weight_injury=preset.weight_injury,
                weight_league=preset.weight_league,
                home_advantage=preset.home_advantage,
                home_win_baseline=preset.home_win_baseline,
                away_win_baseline=preset.away_win_baseline,
                draw_baseline=preset.draw_baseline,
                draw_delta=preset.draw_delta,
                draw_max=preset.draw_max,
                draw_min=preset.draw_min,
                confidence_threshold=preset.confidence_threshold,
                min_prob_diff=preset.min_prob_diff,
                strong_recommend_threshold=preset.strong_recommend_threshold,
                discovery_threshold=preset.discovery_threshold,
                value_odds_min=preset.value_odds_min,
                value_odds_max=preset.value_odds_max,
                poisson_lambda_cap=preset.poisson_lambda_cap,
                poisson_home_boost=preset.poisson_home_boost,
                form_window=preset.form_window,
                form_decay=preset.form_decay,
                form_away_discount=preset.form_away_discount,
            )
            db.add(config)
        
        # 应用校准值
        for key, value in calibrated.items():
            if hasattr(config, key):
                setattr(config, key, value)
        
        config.is_custom = 1
        db.commit()
        
        # 清除缓存
        invalidate_cache()
        
        result["saved"] = True
        result["message"] = f"已校准并保存 {league_code} 参数"
    else:
        result["saved"] = False
        result["message"] = f"已采集 {league_code} 数据，校准结果预览（未保存）"
    
    return result
