from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Enum as SAEnum, Date
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum


class Team(Base):
    """球队表"""
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True, comment="球队名称")
    short_name = Column(String(20), comment="简称")
    logo_url = Column(String(500), comment="队徽URL")
    league = Column(String(50), nullable=False, comment="所属联赛")
    country = Column(String(50), comment="国家")
    elo_rating = Column(Float, default=1500.0, comment="当前综合ELO评分")
    elo_rating_league = Column(Float, default=1500.0, comment="联赛专用ELO评分")
    elo_rating_cup = Column(Float, default=1500.0, comment="杯赛专用ELO评分")
    elo_season = Column(String(20), comment="ELO赛季")
    elo_updated_at = Column(DateTime(timezone=True), comment="ELO最后更新时间")
    elo_source = Column(String(50), comment="ELO数据来源")
    attack_strength = Column(Float, comment="进攻强度")
    defense_strength = Column(Float, comment="防守强度")
    home_advantage = Column(Float, default=1.1, comment="主场优势系数")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # 关系
    home_matches = relationship("Match", foreign_keys="Match.home_team_id", back_populates="home_team")
    away_matches = relationship("Match", foreign_keys="Match.away_team_id", back_populates="away_team")
    elo_history = relationship("TeamEloHistory", back_populates="team", cascade="all, delete-orphan")


class TeamEloHistory(Base):
    """球队ELO历史记录表（按赛季）"""
    __tablename__ = "team_elo_history"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, comment="球队ID")
    season = Column(String(20), nullable=False, comment="赛季 如 2024-2025")
    competition_type = Column(String(20), default='all', comment="赛事类型: league/cup/all")
    elo_rating = Column(Float, nullable=False, comment="ELO评分")
    rank = Column(Integer, comment="联赛排名")
    source = Column(String(50), default="manual", comment="数据来源: clubelo/manual/api/dynamic")
    source_url = Column(String(500), comment="数据来源URL")
    collected_at = Column(DateTime(timezone=True), comment="采集时间")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # 关系
    team = relationship("Team", back_populates="elo_history")


class MatchStatus(str, enum.Enum):
    SCHEDULED = "scheduled"
    LIVE = "live"
    FINISHED = "finished"
    POSTPONED = "postponed"
    CANCELLED = "cancelled"


class Match(Base):
    """比赛表"""
    __tablename__ = "matches"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    league = Column(String(50), nullable=False, index=True, comment="联赛")
    season = Column(String(20), comment="赛季 如 2025-2026")
    round = Column(String(20), comment="轮次")
    home_team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, comment="主队ID")
    away_team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, comment="客队ID")
    match_time = Column(DateTime(timezone=True), nullable=False, comment="比赛时间")
    venue = Column(String(200), comment="比赛场地")
    status = Column(SAEnum(MatchStatus), default=MatchStatus.SCHEDULED, comment="比赛状态")
    home_score = Column(Integer, comment="主队进球")
    away_score = Column(Integer, comment="客队进球")
    half_score = Column(String(20), comment="半场比分 如 1:1")
    total_goals = Column(Integer, comment="总进球数")
    half_full_result = Column(String(10), comment="半全场结果 如 HH(主胜-主胜)/HD(主胜-平)...")
    external_id = Column(String(50), comment="外部数据源ID")
    match_num = Column(String(20), comment="当日编号 如周四001")
    match_date = Column(Date, comment="比赛日期")
    period = Column(String(20), comment="竞彩期次 如260811")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # 关系
    home_team = relationship("Team", foreign_keys=[home_team_id], back_populates="home_matches")
    away_team = relationship("Team", foreign_keys=[away_team_id], back_populates="away_matches")
    odds = relationship("Odds", back_populates="match", cascade="all, delete-orphan")
    predictions = relationship("Prediction", back_populates="match", cascade="all, delete-orphan")
