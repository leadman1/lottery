from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, JSON, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class ParlayRecord(Base):
    """2串1投注记录表"""
    __tablename__ = "parlay_records"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # 组合信息
    combo_id = Column(String(100), unique=True, nullable=False, comment="组合唯一ID")
    combo_type = Column(String(20), comment="组合类型: value_bet/cold_surprise/mixed/normal")
    total_odds = Column(Float, nullable=False, comment="总赔率")
    confidence = Column(Float, nullable=False, comment="置信度")
    
    # 比赛信息（JSON存储两场比赛的详细信息）
    matches = Column(JSON, nullable=False, comment="比赛列表JSON")
    
    # 投注状态
    status = Column(String(20), default="pending", comment="状态: pending/won/lost/half")
    stake = Column(Float, default=1.0, comment="投注金额")
    profit = Column(Float, default=0.0, comment="盈利")
    
    # 每日2串1扩展字段
    bet_date = Column(String(10), index=True, comment="投注日期 YYYY-MM-DD（每日唯一）")
    period = Column(String(20), index=True, comment="竞彩期次 如260811（按期次唯一）")
    period_index = Column(Integer, default=1, comment="当期第几单 1=第一单")
    bet_mode = Column(String(20), comment="资金模式: fixed固定/recovery回本追盈")
    round_id = Column(Integer, comment="轮次编号（回本追盈模式）")
    round_index = Column(Integer, comment="本轮第几单")
    cumulative_loss = Column(Float, default=0.0, comment="投注时的本轮累计亏损")
    round_result = Column(String(20), comment="本轮结局: won/stop_loss/ongoing")
    
    # 时间
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    settled_at = Column(DateTime(timezone=True), comment="结算时间")
    
    # 备注
    note = Column(Text, comment="备注")
