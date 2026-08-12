"""
独立Elo评分系统 - 数据模型
每个联赛拥有独立的Elo评分池，基于联赛内部历史战绩计算
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Index, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class LeagueElo(Base):
    """
    联赛独立Elo评分表
    
    每个联赛维护自己独立的Elo评分系统，确保：
    1. Elo仅反映该联赛内的相对实力
    2. 避免跨联赛Elo比较导致的不准确
    3. 支持联赛专属的主场优势参数
    """
    __tablename__ = "league_elo"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # 联赛标识
    league_code = Column(String(20), nullable=False, comment="联赛代码，如K1, EPL, LALIGA")
    league_name = Column(String(50), comment="联赛名称，如K联赛，英超")
    
    # 球队信息
    team_name = Column(String(100), nullable=False, comment="球队名称")
    team_name_en = Column(String(100), comment="球队英文名")
    
    # Elo评分
    elo_rating = Column(Float, default=1500.0, nullable=False, comment="当前Elo评分")
    elo_initial = Column(Float, default=1500.0, comment="初始Elo值")
    
    # Elo参数（联赛特化）
    k_value = Column(Float, default=32.0, comment="K值，学习率")
    home_advantage = Column(Float, default=65.0, comment="主场优势加成(分)")
    
    # 统计信息
    match_count = Column(Integer, default=0, comment="参与比赛总数")
    win_count = Column(Integer, default=0, comment="胜场数")
    draw_count = Column(Integer, default=0, comment="平场数")
    loss_count = Column(Integer, default=0, comment="负场数")
    
    # 主场统计
    home_match_count = Column(Integer, default=0, comment="主场比赛数")
    home_win_count = Column(Integer, default=0, comment="主场胜场数")
    
    # 时间戳
    elo_updated_at = Column(DateTime(timezone=True), comment="Elo最后更新时间")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # 索引和约束
    __table_args__ = (
        UniqueConstraint('league_code', 'team_name', name='uq_league_team'),
        Index('idx_league_elo', 'league_code', 'elo_rating'),
        Index('idx_team_name', 'team_name'),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "league_code": self.league_code,
            "league_name": self.league_name,
            "team_name": self.team_name,
            "team_name_en": self.team_name_en,
            "elo_rating": round(self.elo_rating, 1),
            "elo_initial": self.elo_initial,
            "k_value": self.k_value,
            "home_advantage": self.home_advantage,
            "match_count": self.match_count,
            "win_count": self.win_count,
            "draw_count": self.draw_count,
            "loss_count": self.loss_count,
            "home_match_count": self.home_match_count,
            "home_win_count": self.home_win_count,
            "elo_updated_at": self.elo_updated_at.isoformat() if self.elo_updated_at else None,
        }


class LeagueEloHistory(Base):
    """
    Elo历史变化记录表
    
    记录每次Elo变化的详情，用于追溯和分析
    """
    __tablename__ = "league_elo_history"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # 关联信息
    league_code = Column(String(20), nullable=False, comment="联赛代码")
    team_name = Column(String(100), nullable=False, comment="球队名称")
    
    # Elo变化
    elo_before = Column(Float, comment="变化前Elo")
    elo_after = Column(Float, comment="变化后Elo")
    elo_change = Column(Float, comment="Elo变化量")
    
    # 比赛信息
    match_id = Column(String(50), comment="比赛ID")
    match_date = Column(DateTime(timezone=True), comment="比赛日期")
    is_home = Column(Integer, comment="是否为主场比赛(1=是,0=否)")
    
    # 对手信息
    opponent = Column(String(100), comment="对手名称")
    opponent_elo_before = Column(Float, comment="对手变化前Elo")
    
    # 结果
    actual_result = Column(Float, comment="实际结果(胜=1,平=0.5,负=0)")
    expected_result = Column(Float, comment="预期结果(Elo计算的胜率)")
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index('idx_elo_history_team', 'league_code', 'team_name'),
        Index('idx_elo_history_date', 'match_date'),
    )


class LeagueEloConfig(Base):
    """
    联赛Elo配置表
    
    存储每个联赛的Elo计算参数
    """
    __tablename__ = "league_elo_config"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    league_code = Column(String(20), nullable=False, unique=True, comment="联赛代码")
    league_name = Column(String(50), comment="联赛名称")
    
    # Elo参数
    initial_elo = Column(Float, default=1500.0, comment="初始Elo")
    k_value = Column(Float, default=32.0, comment="K值")
    home_advantage = Column(Float, default=65.0, comment="主场优势(分)")
    
    # 额外参数
    rating_floor = Column(Float, default=1000.0, comment="Elo下限")
    rating_ceiling = Column(Float, default=2000.0, comment="Elo上限")
    
    # 统计
    team_count = Column(Integer, default=0, comment="球队数量")
    match_count = Column(Integer, default=0, comment="总比赛数")
    
    # 赛季信息
    current_season = Column(String(20), comment="当前赛季")
    current_round = Column(Integer, default=0, comment="当前轮次")
    
    # 状态
    is_initialized = Column(Integer, default=0, comment="是否已初始化(1=是,0=否)")
    last_updated = Column(DateTime(timezone=True), comment="最后更新时间")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def to_dict(self):
        return {
            "league_code": self.league_code,
            "league_name": self.league_name,
            "initial_elo": self.initial_elo,
            "k_value": self.k_value,
            "home_advantage": self.home_advantage,
            "rating_floor": self.rating_floor,
            "rating_ceiling": self.rating_ceiling,
            "team_count": self.team_count,
            "match_count": self.match_count,
            "current_season": self.current_season,
            "current_round": self.current_round,
            "is_initialized": bool(self.is_initialized),
        }
