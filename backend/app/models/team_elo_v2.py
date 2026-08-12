"""
独立Elo评分系统 v2.0 - 数据模型

架构设计：
1. TeamEloCurrent - 球队当前Elo（实时更新）
2. TeamEloRound - 每轮比赛Elo快照
3. TeamEloHistory - Elo变化历史
4. LeagueEloConfig - 联赛配置
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Index, UniqueConstraint
from sqlalchemy.sql import func
from app.database import Base
from app.models.league_elo import LeagueEloConfig


class TeamEloCurrent(Base):
    """
    球队当前Elo评分表
    
    实时更新的球队Elo评分，每次比赛结果录入时更新
    """
    __tablename__ = "team_elo_current"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # 球队信息
    team_id = Column(String(50), comment="球队ID")
    team_name = Column(String(100), nullable=False, comment="球队名称")
    team_name_en = Column(String(100), comment="球队英文名")
    
    # 联赛信息
    league_code = Column(String(20), nullable=False, comment="联赛代码")
    league_name = Column(String(50), comment="联赛名称")
    
    # 当前Elo评分
    elo_rating = Column(Float, default=1500.0, nullable=False, comment="当前Elo评分")
    elo_initial = Column(Float, default=1500.0, comment="初始Elo值")
    
    # Elo参数
    k_value = Column(Float, default=32.0, comment="K值")
    home_advantage = Column(Float, default=65.0, comment="主场优势")
    
    # 统计数据
    match_count = Column(Integer, default=0, comment="累计比赛数")
    win_count = Column(Integer, default=0, comment="胜场数")
    draw_count = Column(Integer, default=0, comment="平场数")
    loss_count = Column(Integer, default=0, comment="负场数")
    goal_scored = Column(Integer, default=0, comment="总进球")
    goal_conceded = Column(Integer, default=0, comment="总失球")
    
    # 主场比赛统计
    home_match_count = Column(Integer, default=0, comment="主场比赛数")
    home_win_count = Column(Integer, default=0, comment="主场胜场数")
    
    # 时间戳
    elo_updated_at = Column(DateTime(timezone=True), comment="Elo最后更新时间")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint('league_code', 'team_name', name='uq_elo_team_league'),
        Index('idx_elo_current_league', 'league_code', 'elo_rating'),
        Index('idx_elo_current_team', 'team_name'),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "team_id": self.team_id,
            "team_name": self.team_name,
            "team_name_en": self.team_name_en,
            "league_code": self.league_code,
            "league_name": self.league_name,
            "elo_rating": round(self.elo_rating, 1),
            "elo_initial": self.elo_initial,
            "k_value": self.k_value,
            "home_advantage": self.home_advantage,
            "match_count": self.match_count,
            "win_count": self.win_count,
            "draw_count": self.draw_count,
            "loss_count": self.loss_count,
            "goals_scored": self.goal_scored,
            "goals_conceded": self.goal_conceded,
            "home_match_count": self.home_match_count,
            "home_win_count": self.home_win_count,
            "win_rate": round(self.win_count / self.match_count, 3) if self.match_count > 0 else 0,
            "goal_diff": self.goal_scored - self.goal_conceded,
            "elo_updated_at": self.elo_updated_at.isoformat() if self.elo_updated_at else None,
        }


class TeamEloRound(Base):
    """
    每轮比赛Elo快照表
    
    记录每轮比赛结束后的Elo状态，用于展示Elo变化趋势
    """
    __tablename__ = "team_elo_round"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # 球队信息
    team_name = Column(String(100), nullable=False, comment="球队名称")
    league_code = Column(String(20), nullable=False, comment="联赛代码")
    season = Column(String(20), nullable=False, comment="赛季")
    
    # 轮次信息
    round_number = Column(Integer, nullable=False, comment="轮次号")
    round_name = Column(String(50), comment="轮次名称，如 第10轮")
    match_date = Column(DateTime(timezone=True), comment="该轮比赛日期")
    
    # Elo快照
    elo = Column(Float, nullable=False, comment="该轮结束后Elo")
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index('idx_elo_round_team', 'league_code', 'season', 'team_name'),
        Index('idx_elo_round_round', 'league_code', 'season', 'round_number'),
    )


class TeamEloLog(Base):
    """
    Elo历史变化记录表
    
    记录每次Elo变化的详情，用于追溯和分析
    """
    __tablename__ = "team_elo_log"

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
    round_number = Column(Integer, comment="轮次")
    is_home = Column(Integer, comment="是否为主场比赛(1=是,0=否)")
    
    # 对手信息
    opponent = Column(String(100), comment="对手名称")
    opponent_elo_before = Column(Float, comment="对手变化前Elo")
    
    # 结果
    actual_result = Column(Float, comment="实际结果(胜=1,平=0.5,负=0)")
    expected_result = Column(Float, comment="预期结果(Elo计算的胜率)")
    
    # 比分
    home_score = Column(Integer, comment="主队进球")
    away_score = Column(Integer, comment="客队进球")
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index('idx_elo_log_team', 'league_code', 'team_name'),
        Index('idx_elo_log_date', 'match_date'),
    )


class TeamEloSeasonTransition(Base):
    """
    Elo赛季过渡记录表
    
    记录每个赛季转换时各球队的Elo变化，用于追溯和分析
    """
    __tablename__ = "team_elo_season_transition"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # 关联信息
    league_code = Column(String(20), nullable=False, comment="联赛代码")
    from_season = Column(String(20), nullable=False, comment="起始赛季")
    to_season = Column(String(20), nullable=False, comment="目标赛季")
    team_name = Column(String(100), nullable=False, comment="球队名称")
    
    # Elo变化
    old_elo = Column(Float, comment="过渡前Elo")
    new_elo = Column(Float, comment="过渡后Elo")
    adjustment_reason = Column(String(50), comment="调整原因: continued/demoted/promoted/new_team")
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index('idx_transition_league', 'league_code', 'from_season', 'to_season'),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "league_code": self.league_code,
            "from_season": self.from_season,
            "to_season": self.to_season,
            "team_name": self.team_name,
            "old_elo": round(self.old_elo, 1) if self.old_elo else None,
            "new_elo": round(self.new_elo, 1) if self.new_elo else None,
            "elo_change": round(self.new_elo - self.old_elo, 1) if self.old_elo and self.new_elo else None,
            "adjustment_reason": self.adjustment_reason,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
