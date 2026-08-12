from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Prediction(Base):
    """预测记录表"""
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False, comment="比赛ID")
    model_version = Column(String(50), nullable=False, comment="模型版本")
    home_win_prob = Column(Float, nullable=False, comment="主胜概率")
    draw_prob = Column(Float, nullable=False, comment="平局概率")
    away_win_prob = Column(Float, nullable=False, comment="客胜概率")
    predicted_home_score = Column(Float, comment="预测主队进球")
    predicted_away_score = Column(Float, comment="预测客队进球")
    over_2_5_prob = Column(Float, comment="大球概率")
    confidence = Column(Float, comment="置信度")
    recommendation = Column(String(50), comment="推荐投注")
    predicted_direction = Column(String(20), comment="预测赛果：home_win/draw/away_win")
    is_correct = Column(Boolean, comment="预测推荐是否正确")
    
    # 发现（EV价值投注）相关字段
    is_discovery = Column(Boolean, default=False, comment="是否为发现（EV>5%）")
    discovery_direction = Column(String(20), comment="发现方向：home_win/draw/away_win")
    discovery_ev = Column(Float, comment="发现EV值")
    discovery_correct = Column(Boolean, comment="发现是否正确")
    
    # EV加权置信度相关字段（v3.0）
    ev = Column(Float, default=0, comment="期望值 EV = prob × odds - 1")
    ev_pass = Column(Boolean, default=False, comment="是否通过EV门禁")
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="预测时间")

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
