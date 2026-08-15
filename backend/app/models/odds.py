from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship, backref
from sqlalchemy.sql import func
from app.database import Base


class Odds(Base):
    """赔率表 - 包含所有竞彩玩法赔率"""
    __tablename__ = "odds"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False, comment="比赛ID")
    bookmaker = Column(String(100), nullable=False, comment="博彩公司名称")

    # 胜平负 (HAD)
    home_win = Column(Float, nullable=False, comment="主胜赔率")
    draw = Column(Float, nullable=False, comment="平局赔率")
    away_win = Column(Float, nullable=False, comment="客胜赔率")

    # 让球胜平负 (HHAD)
    handicap = Column(Float, comment="让球盘口")
    handicap_home = Column(Float, comment="让球主胜赔率")
    handicap_draw = Column(Float, comment="让球平局赔率")
    handicap_away = Column(Float, comment="让球客胜赔率")

    # 比分赔率 (CRS) - JSON格式存储所有比分组合
    score_odds = Column(JSON, comment="比分赔率 {s00s00: 18.0, s00s01: 13.0, ...}")

    # 总进球赔率 (TTG) - JSON格式存储 0-7+ 球赔率
    total_goals_odds = Column(JSON, comment="总进球赔率 {s0: 18.0, s1: 6.0, ...}")

    # 半全场赔率 (HAFU) - JSON格式存储 9 种组合
    half_full_odds = Column(JSON, comment="半全场赔率 {hh: 2.30, hd: 5.10, ...}")

    fetched_at = Column(DateTime(timezone=True), server_default=func.now(), comment="抓取时间")

    # 关系
    match = relationship("Match", back_populates="odds")


class OddsHistory(Base):
    """赔率变化历史表"""
    __tablename__ = "odds_history"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False, comment="比赛ID")
    bookmaker = Column(String(100), nullable=False, comment="博彩公司")
    home_win = Column(Float, nullable=False)
    draw = Column(Float, nullable=False)
    away_win = Column(Float, nullable=False)
    handicap = Column(Float, comment="让球盘口")
    recorded_at = Column(DateTime(timezone=True), server_default=func.now(), comment="记录时间")


class MatchFeature(Base):
    """比赛特征分析表"""
    __tablename__ = "match_features"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False, comment="比赛ID", unique=True)

    # 主客场统计
    home_stats = Column(JSON, comment="主队主客场统计")
    away_stats = Column(JSON, comment="客队主客场统计")

    # 场均数据
    goal_avg = Column(JSON, comment="场均进球 {home: x, away: y}")
    loss_goal_avg = Column(JSON, comment="场均失球 {home: x, away: y}")

    # 同主客场统计
    same_home_away = Column(JSON, comment="同主客场交锋统计")

    # 最近一场
    last_match = Column(JSON, comment="最近一场统计")

    fetched_at = Column(DateTime(timezone=True), server_default=func.now(), comment="抓取时间")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    match = relationship("Match", backref=backref("feature", uselist=False))


class HeadToHead(Base):
    """历史交锋记录表"""
    __tablename__ = "head_to_head"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False, index=True, comment="当前比赛ID")

    # 交锋记录
    match_date = Column(String(20), comment="比赛日期")
    league = Column(String(50), comment="赛事名称")
    home_team = Column(String(100), comment="主队")
    away_team = Column(String(100), comment="客队")
    full_score = Column(String(20), comment="全场比分")
    half_score = Column(String(20), comment="半场比分")
    result = Column(String(20), comment="结果 (home/away/draw)")
    total_goals = Column(Integer, comment="总进球数")

    # 统计汇总
    statistics = Column(JSON, comment="交锋统计汇总")

    fetched_at = Column(DateTime(timezone=True), server_default=func.now(), comment="抓取时间")

    match = relationship("Match", backref="head_to_head_records")


class RecentForm(Base):
    """比赛近况记录表"""
    __tablename__ = "recent_form"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False, index=True, comment="当前比赛ID")
    team_side = Column(String(10), nullable=False, comment="球队方向: home/away")

    # 近况记录
    match_date = Column(String(20), comment="比赛日期")
    league = Column(String(50), comment="赛事名称")
    home_team = Column(String(100), comment="主队")
    away_team = Column(String(100), comment="客队")
    full_score = Column(String(20), comment="全场比分")
    half_score = Column(String(20), comment="半场比分")
    result = Column(String(20), comment="比赛结果")
    winning_team = Column(String(20), comment="获胜方")

    fetched_at = Column(DateTime(timezone=True), server_default=func.now(), comment="抓取时间")

    match = relationship("Match", backref="recent_form_records")


class InjurySuspension(Base):
    """伤停信息表"""
    __tablename__ = "injury_suspension"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False, index=True, comment="比赛ID")
    team_side = Column(String(10), nullable=False, comment="球队方向: home/away")

    # 球员信息
    player_name = Column(String(100), comment="球员姓名")
    player_number = Column(String(10), comment="球衣号码")
    position = Column(String(50), comment="位置")
    is_injured = Column(Integer, default=0, comment="是否伤病: 0/1")
    is_suspended = Column(Integer, default=0, comment="是否停赛: 0/1")
    appearances = Column(Integer, comment="出场次数")
    starts = Column(Integer, comment="首发次数")

    fetched_at = Column(DateTime(timezone=True), server_default=func.now(), comment="抓取时间")

    match = relationship("Match", backref="injury_suspension_records")


class MatchAnalysis(Base):
    """比赛综合分析数据表 (支持率、赔率历史等)"""
    __tablename__ = "match_analysis"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False, comment="比赛ID", unique=True)

    # 支持率 (投注比例)
    support_rate = Column(JSON, comment="支持率 {HHAD: {h: x%, d: y%, a: z%}, HAD: {...}}")

    # 赔率历史摘要
    odds_history = Column(JSON, comment="赔率变化历史")

    # 积分榜
    standings = Column(JSON, comment="积分榜数据")

    # 未来赛事
    future_matches = Column(JSON, comment="未来赛程")

    # 射手信息
    top_players = Column(JSON, comment="核心射手信息")

    fetched_at = Column(DateTime(timezone=True), server_default=func.now(), comment="抓取时间")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    match = relationship("Match", backref=backref("analysis", uselist=False))




