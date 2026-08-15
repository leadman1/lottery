from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Prediction(Base):
    """预测记录表（合并版）"""
    __tablename__ = "predictions"

    # ===== 基础字段 =====
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False, comment="比赛ID")
    model_version = Column(String(50), nullable=False, comment="模型版本")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="预测时间")
    
    # ===== 球队信息 =====
    league_code = Column(String(20), default='DEFAULT', comment="联赛代码")
    home_team = Column(String(100), comment="主队名称")
    away_team = Column(String(100), comment="客队名称")
    
    # ===== 基础概率预测 =====
    home_win_prob = Column(Float, nullable=False, comment="主胜概率")
    draw_prob = Column(Float, nullable=False, comment="平局概率")
    away_win_prob = Column(Float, nullable=False, comment="客胜概率")
    
    # ===== 比分预测 =====
    predicted_home_score = Column(Float, comment="预测主队进球")
    predicted_away_score = Column(Float, comment="预测客队进球")
    predicted_score = Column(String(10), comment="预测比分字符串")
    over_2_5_prob = Column(Float, comment="大球概率")
    
    # ===== 推荐决策 =====
    confidence = Column(Float, comment="置信度")
    recommendation = Column(String(50), comment="推荐投注")
    recommendation_level = Column(String(20), comment="推荐级别")
    predicted_direction = Column(String(20), comment="预测赛果：home_win/draw/away_win")
    
    # ===== EV相关 =====
    ev = Column(Float, default=0, comment="期望值 EV = prob × odds - 1")
    ev_pass = Column(Boolean, default=False, comment="是否通过EV门禁")
    
    # ===== 命中标记 =====
    is_correct = Column(Boolean, comment="预测推荐是否正确")
    actual_score_home = Column(Integer, comment="实际主队进球")
    actual_score_away = Column(Integer, comment="实际客队进球")
    actual_result = Column(String(10), comment="实际赛果")
    
    # ===== 置信度详情 =====
    prob_diff = Column(Float, default=0, comment="概率差")
    factor_agreement = Column(Float, default=0, comment="因子一致性")
    confidence_pass = Column(Integer, default=0, comment="置信度门禁是否通过")
    
    # ===== ELO因子 =====
    elo_prob_home = Column(Float, comment="ELO主胜概率")
    elo_prob_draw = Column(Float, comment="ELO平局概率")
    elo_prob_away = Column(Float, comment="ELO客胜概率")
    
    # ===== 赔率因子 =====
    odds_prob_home = Column(Float, comment="赔率主胜概率")
    odds_prob_draw = Column(Float, comment="赔率平局概率")
    odds_prob_away = Column(Float, comment="赔率客胜概率")
    odds_prob_deviation = Column(Float, comment="赔率概率偏差")
    
    # ===== 近况因子 =====
    form_home_records = Column(Text, comment="主队近况JSON")
    form_away_records = Column(Text, comment="客队近况JSON")
    form_prob_home = Column(Float, comment="近况主胜概率")
    form_prob_draw = Column(Float, comment="近况平局概率")
    form_prob_away = Column(Float, comment="近况客胜概率")
    
    # ===== 交锋因子 =====
    h2h_records = Column(Text, comment="交锋记录JSON")
    h2h_home_wins = Column(Integer, default=0, comment="主队历史胜场")
    h2h_draws = Column(Integer, default=0, comment="历史平局场次")
    h2h_away_wins = Column(Integer, default=0, comment="客队历史胜场")
    h2h_prob_home = Column(Float, comment="交锋主胜概率")
    h2h_prob_draw = Column(Float, comment="交锋平局概率")
    h2h_prob_away = Column(Float, comment="交锋客胜概率")
    
    # ===== 伤停因子 =====
    injury_home = Column(Text, comment="主队伤停JSON")
    injury_away = Column(Text, comment="客队伤停JSON")
    injury_home_penalty = Column(Float, default=0, comment="主队伤停惩罚")
    injury_away_penalty = Column(Float, default=0, comment="客队伤停惩罚")
    
    # ===== 联赛因子 =====
    league_home_baseline = Column(Float, comment="联赛主队基准")
    league_draw_baseline = Column(Float, comment="联赛平局基准")
    league_away_baseline = Column(Float, comment="联赛客队基准")
    league_home_advantage = Column(Float, comment="联赛主场优势")
    
    # ===== 因子权重 =====
    weight_elo = Column(Float, default=0.25, comment="ELO权重")
    weight_odds = Column(Float, default=0.20, comment="赔率权重")
    weight_form = Column(Float, default=0.30, comment="近况权重")
    weight_h2h = Column(Float, default=0.10, comment="交锋权重")
    weight_injury = Column(Float, default=0.10, comment="伤停权重")
    weight_league = Column(Float, default=0.05, comment="联赛权重")
    
    # ===== 最终概率（融合后的） =====
    final_prob_home = Column(Float, comment="最终主胜概率")
    final_prob_draw = Column(Float, comment="最终平局概率")
    final_prob_away = Column(Float, comment="最终客胜概率")
    
    # ===== 价值发现 =====
    is_discovery = Column(Boolean, comment="是否价值发现")
    discovery_direction = Column(String(20), comment="价值发现方向")
    discovery_deviation = Column(Float, comment="价值发现偏差")
    discovery_odds = Column(Float, comment="价值发现赔率")
    discovery_prob = Column(Float, comment="价值发现概率")
    discovery_ev = Column(Float, comment="价值发现EV")
    
    # ===== 更新记录 =====
    analysis_updated_at = Column(DateTime(timezone=True), comment="分析更新时间")

    # 关系
    match = relationship("Match", back_populates="predictions")


class PredictionAccuracy(Base):
    """预测准确率统计表"""
    __tablename__ = "prediction_accuracy"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    model_version = Column(String(50), nullable=False, comment="模型版本")
    date = Column(DateTime(timezone=True), nullable=False, comment="统计日期")
    total_predictions = Column(Integer, default=0, comment="总预测数")
    correct_predictions = Column(Integer, default=0, comment="正确预测数")
    accuracy_rate = Column(Float, default=0.0, comment="准确率")
    league = Column(String(50), comment="联赛")
