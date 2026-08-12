from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class BetSlip(Base):
    """投注单表"""
    __tablename__ = "bet_slips"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), comment="投注单名称，如'2串1'")
    stake = Column(Float, default=10.0, comment="投注金额（总金额）")
    unit_price = Column(Float, default=2.0, comment="单注金额")
    status = Column(String(20), default="pending", comment="状态: pending(待投注), placed(已投注), won(中奖), lost(未中)")
    
    # 计算字段
    selections_count = Column(Integer, default=0, comment="选择场次")
    total_bets = Column(Integer, default=1, comment="总注数（组合数）")
    value_bet_count = Column(Integer, default=0, comment="价值投注数量")
    total_odds = Column(Float, comment="平均赔率")
    min_odds = Column(Float, comment="最低赔率")
    max_odds = Column(Float, comment="最高赔率")
    potential_win_min = Column(Float, comment="最小预期中奖")
    potential_win_max = Column(Float, comment="最大预期中奖")
    
    notes = Column(Text, comment="备注")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # 关系
    selections = relationship("BetSelection", back_populates="slip", cascade="all, delete-orphan")


class BetSelection(Base):
    """投注选项表 - 单场比赛的选择"""
    __tablename__ = "bet_selections"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    slip_id = Column(Integer, ForeignKey("bet_slips.id"), nullable=False, comment="投注单ID")
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False, comment="比赛ID")
    
    # 选择的投注类型: home_win(主胜), draw(平), away_win(客胜)
    # handicap_home_win(让球主胜), handicap_draw(让球平), handicap_away_win(让球客胜)
    bet_type = Column(String(50), nullable=False, comment="投注类型")
    odds = Column(Float, nullable=False, comment="赔率")
    selection_group = Column(String(50), comment="选择组ID（同一场比赛的选项在同一组）")
    
    # 价值投注标记
    is_value_bet = Column(Integer, default=0, comment="是否为价值投注/发现: 0-否, 1-是")
    value_bet_ev = Column(Float, comment="价值投注的EV值")
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # 关系
    slip = relationship("BetSlip", back_populates="selections")
