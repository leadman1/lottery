# -*- coding: utf-8 -*-
"""
合并 predictions 和 prediction_analysis 表
- 以 predictions 表为基础
- 将 prediction_analysis 的详细数据迁移过来
- 删除 prediction_analysis 表
"""

import sys
sys.path.insert(0, '.')

from app.database import SessionLocal, engine
from app.models.prediction import Prediction
from app.models.odds import PredictionAnalysis
from sqlalchemy import text
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def add_missing_columns():
    """为 predictions 表添加缺失的列"""
    # 需要从 prediction_analysis 添加到 predictions 的列
    columns_to_add = [
        # 球队信息
        ("league_code", "VARCHAR(20) DEFAULT 'DEFAULT'"),
        ("home_team", "VARCHAR(100)"),
        ("away_team", "VARCHAR(100)"),
        # ELO因子
        ("elo_prob_home", "REAL"),
        ("elo_prob_draw", "REAL"),
        ("elo_prob_away", "REAL"),
        # 赔率因子
        ("odds_prob_home", "REAL"),
        ("odds_prob_draw", "REAL"),
        ("odds_prob_away", "REAL"),
        ("odds_prob_deviation", "REAL"),
        # 近况因子
        ("form_home_records", "TEXT"),
        ("form_away_records", "TEXT"),
        ("form_prob_home", "REAL"),
        ("form_prob_draw", "REAL"),
        ("form_prob_away", "REAL"),
        # 交锋因子
        ("h2h_records", "TEXT"),
        ("h2h_home_wins", "INTEGER DEFAULT 0"),
        ("h2h_draws", "INTEGER DEFAULT 0"),
        ("h2h_away_wins", "INTEGER DEFAULT 0"),
        ("h2h_prob_home", "REAL"),
        ("h2h_prob_draw", "REAL"),
        ("h2h_prob_away", "REAL"),
        # 伤停因子
        ("injury_home", "TEXT"),
        ("injury_away", "TEXT"),
        ("injury_home_penalty", "REAL DEFAULT 0"),
        ("injury_away_penalty", "REAL DEFAULT 0"),
        # 联赛因子
        ("league_home_baseline", "REAL"),
        ("league_draw_baseline", "REAL"),
        ("league_away_baseline", "REAL"),
        ("league_home_advantage", "REAL"),
        # 因子权重
        ("weight_elo", "REAL DEFAULT 0.25"),
        ("weight_odds", "REAL DEFAULT 0.20"),
        ("weight_form", "REAL DEFAULT 0.30"),
        ("weight_h2h", "REAL DEFAULT 0.10"),
        ("weight_injury", "REAL DEFAULT 0.10"),
        ("weight_league", "REAL DEFAULT 0.05"),
        # 最终概率（与基础概率可能不同）
        ("final_prob_home", "REAL"),
        ("final_prob_draw", "REAL"),
        ("final_prob_away", "REAL"),
        # 置信度详情
        ("prob_diff", "REAL DEFAULT 0"),
        ("factor_agreement", "REAL DEFAULT 0"),
        ("confidence_pass", "INTEGER DEFAULT 0"),
        ("recommendation_level", "VARCHAR(20)"),
        # 价值发现
        ("discovery_deviation", "REAL"),
        ("discovery_odds", "REAL"),
        ("discovery_prob", "REAL"),
        ("discovery_ev", "REAL"),
        # 比分预测详情
        ("predicted_score", "VARCHAR(10)"),
        # 实际比分
        ("actual_score_home", "INTEGER"),
        ("actual_score_away", "INTEGER"),
        ("actual_result", "VARCHAR(10)"),
        # 更新时间
        ("analysis_updated_at", "DATETIME"),
    ]
    
    conn = engine.connect()
    try:
        for col_name, col_type in columns_to_add:
            try:
                sql = f"ALTER TABLE predictions ADD COLUMN {col_name} {col_type}"
                conn.execute(text(sql))
                logger.info(f"添加列: {col_name}")
            except Exception as e:
                if "duplicate column name" in str(e).lower() or "已存在" in str(e):
                    logger.info(f"列已存在: {col_name}")
                else:
                    logger.warning(f"添加列失败 {col_name}: {e}")
        conn.commit()
    finally:
        conn.close()

def merge_data():
    """将 prediction_analysis 数据迁移到 predictions 表"""
    db = SessionLocal()
    try:
        # 获取所有 prediction_analysis 记录
        analyses = db.query(PredictionAnalysis).all()
        logger.info(f"找到 {len(analyses)} 条 prediction_analysis 记录")
        
        merged_count = 0
        for analysis in analyses:
            # 查找对应的 prediction 记录
            prediction = db.query(Prediction).filter(
                Prediction.match_id == analysis.match_id
            ).first()
            
            if prediction:
                # 更新 prediction 记录，添加详细数据
                if analysis.league_code:
                    prediction.league_code = analysis.league_code
                if analysis.home_team:
                    prediction.home_team = analysis.home_team
                if analysis.away_team:
                    prediction.away_team = analysis.away_team
                
                # ELO
                if analysis.elo_prob_home is not None:
                    prediction.elo_prob_home = analysis.elo_prob_home
                if analysis.elo_prob_draw is not None:
                    prediction.elo_prob_draw = analysis.elo_prob_draw
                if analysis.elo_prob_away is not None:
                    prediction.elo_prob_away = analysis.elo_prob_away
                
                # 赔率概率
                if analysis.odds_prob_home is not None:
                    prediction.odds_prob_home = analysis.odds_prob_home
                if analysis.odds_prob_draw is not None:
                    prediction.odds_prob_draw = analysis.odds_prob_draw
                if analysis.odds_prob_away is not None:
                    prediction.odds_prob_away = analysis.odds_prob_away
                
                # 近况
                if analysis.form_home_records:
                    prediction.form_home_records = analysis.form_home_records
                if analysis.form_away_records:
                    prediction.form_away_records = analysis.form_away_records
                if analysis.form_prob_home is not None:
                    prediction.form_prob_home = analysis.form_prob_home
                if analysis.form_prob_draw is not None:
                    prediction.form_prob_draw = analysis.form_prob_draw
                if analysis.form_prob_away is not None:
                    prediction.form_prob_away = analysis.form_prob_away
                
                # 交锋
                if analysis.h2h_records:
                    prediction.h2h_records = analysis.h2h_records
                prediction.h2h_home_wins = analysis.h2h_home_wins or 0
                prediction.h2h_draws = analysis.h2h_draws or 0
                prediction.h2h_away_wins = analysis.h2h_away_wins or 0
                if analysis.h2h_prob_home is not None:
                    prediction.h2h_prob_home = analysis.h2h_prob_home
                if analysis.h2h_prob_draw is not None:
                    prediction.h2h_prob_draw = analysis.h2h_prob_draw
                if analysis.h2h_prob_away is not None:
                    prediction.h2h_prob_away = analysis.h2h_prob_away
                
                # 伤停
                if analysis.injury_home:
                    prediction.injury_home = analysis.injury_home
                if analysis.injury_away:
                    prediction.injury_away = analysis.injury_away
                if analysis.injury_home_penalty is not None:
                    prediction.injury_home_penalty = analysis.injury_home_penalty
                if analysis.injury_away_penalty is not None:
                    prediction.injury_away_penalty = analysis.injury_away_penalty
                
                # 联赛
                if analysis.league_home_baseline is not None:
                    prediction.league_home_baseline = analysis.league_home_baseline
                if analysis.league_draw_baseline is not None:
                    prediction.league_draw_baseline = analysis.league_draw_baseline
                if analysis.league_away_baseline is not None:
                    prediction.league_away_baseline = analysis.league_away_baseline
                if analysis.league_home_advantage is not None:
                    prediction.league_home_advantage = analysis.league_home_advantage
                
                # 权重
                if analysis.weight_elo is not None:
                    prediction.weight_elo = analysis.weight_elo
                if analysis.weight_odds is not None:
                    prediction.weight_odds = analysis.weight_odds
                if analysis.weight_form is not None:
                    prediction.weight_form = analysis.weight_form
                if analysis.weight_h2h is not None:
                    prediction.weight_h2h = analysis.weight_h2h
                if analysis.weight_injury is not None:
                    prediction.weight_injury = analysis.weight_injury
                if analysis.weight_league is not None:
                    prediction.weight_league = analysis.weight_league
                
                # 最终概率
                if analysis.final_prob_home is not None:
                    prediction.final_prob_home = analysis.final_prob_home
                if analysis.final_prob_draw is not None:
                    prediction.final_prob_draw = analysis.final_prob_draw
                if analysis.final_prob_away is not None:
                    prediction.final_prob_away = analysis.final_prob_away
                
                # 置信度详情
                if analysis.prob_diff is not None:
                    prediction.prob_diff = analysis.prob_diff
                if analysis.factor_agreement is not None:
                    prediction.factor_agreement = analysis.factor_agreement
                prediction.confidence_pass = analysis.confidence_pass or 0
                if analysis.recommendation_level:
                    prediction.recommendation_level = analysis.recommendation_level
                
                # 价值发现
                if analysis.is_discovery is not None:
                    prediction.is_discovery = bool(analysis.is_discovery)
                if analysis.discovery_direction:
                    prediction.discovery_direction = analysis.discovery_direction
                if analysis.discovery_deviation is not None:
                    prediction.discovery_deviation = analysis.discovery_deviation
                if analysis.discovery_odds is not None:
                    prediction.discovery_odds = analysis.discovery_odds
                if analysis.discovery_prob is not None:
                    prediction.discovery_prob = analysis.discovery_prob
                
                # 比分
                if analysis.predicted_score:
                    prediction.predicted_score = analysis.predicted_score
                
                # 实际比分
                if analysis.actual_score_home is not None:
                    prediction.actual_score_home = analysis.actual_score_home
                if analysis.actual_score_away is not None:
                    prediction.actual_score_away = analysis.actual_score_away
                if analysis.actual_result:
                    prediction.actual_result = analysis.actual_result
                
                # 更新时间和命中标记
                prediction.analysis_updated_at = analysis.analysis_updated_at
                if analysis.is_correct is not None:
                    prediction.is_correct = bool(analysis.is_correct)
                
                merged_count += 1
            else:
                logger.warning(f"未找到 match_id={analysis.match_id} 对应的 prediction 记录")
        
        db.commit()
        logger.info(f"成功合并 {merged_count} 条记录")
        
    except Exception as e:
        db.rollback()
        logger.error(f"合并数据失败: {e}")
        raise
    finally:
        db.close()

def drop_prediction_analysis_table():
    """删除 prediction_analysis 表"""
    conn = engine.connect()
    try:
        sql = "DROP TABLE IF EXISTS prediction_analysis"
        conn.execute(text(sql))
        conn.commit()
        logger.info("已删除 prediction_analysis 表")
    except Exception as e:
        logger.error(f"删除表失败: {e}")
    finally:
        conn.close()

def main():
    logger.info("=" * 50)
    logger.info("开始合并 predictions 和 prediction_analysis 表")
    logger.info("=" * 50)
    
    # 1. 添加缺失的列
    logger.info("\n[1/4] 为 predictions 表添加缺失的列...")
    add_missing_columns()
    
    # 2. 迁移数据
    logger.info("\n[2/4] 迁移数据...")
    merge_data()
    
    # 3. 删除旧表
    logger.info("\n[3/4] 删除旧表...")
    drop_prediction_analysis_table()
    
    logger.info("\n" + "=" * 50)
    logger.info("合并完成!")
    logger.info("=" * 50)

if __name__ == "__main__":
    main()
