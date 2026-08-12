"""
联赛数据中心 - 数据模型

支持按赛季查看联赛数据
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Index, UniqueConstraint
from sqlalchemy.sql import func
from app.database import Base


class LeagueSeason(Base):
    """
    联赛赛季信息表
    
    存储每个联赛每个赛季的基本信息
    """
    __tablename__ = "league_season"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # 联赛标识
    league_code = Column(String(20), nullable=False, comment="联赛代码，如J1, EPL")
    league_name = Column(String(50), comment="联赛名称")
    
    # 赛季信息
    season = Column(String(20), nullable=False, comment="赛季标识，如2026, 2025-2026")
    season_name = Column(String(50), comment="赛季显示名称，如2026赛季")
    
    # 时间范围
    start_date = Column(DateTime(timezone=True), comment="赛季开始日期")
    end_date = Column(DateTime(timezone=True), comment="赛季结束日期")
    
    # 球队和轮次
    team_count = Column(Integer, default=0, comment="参赛球队数量")
    round_count = Column(Integer, default=0, comment="总轮次")
    current_round = Column(Integer, default=0, comment="当前轮次")
    
    # 赛制规则（JSON格式存储）
    rules = Column(Text, comment="升降级规则等赛制说明")
    
    # 状态
    is_current = Column(Integer, default=0, comment="是否为当前赛季(1=是,0=否)")
    is_active = Column(Integer, default=1, comment="是否活跃(1=是,0=否)")
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # 唯一约束：联赛+赛季
    __table_args__ = (
        UniqueConstraint('league_code', 'season', name='uq_league_season'),
        Index('idx_league_season_code', 'league_code'),
        Index('idx_league_season_current', 'league_code', 'is_current'),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "league_code": self.league_code,
            "league_name": self.league_name,
            "season": self.season,
            "season_name": self.season_name,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "team_count": self.team_count,
            "round_count": self.round_count,
            "current_round": self.current_round,
            "rules": self.rules,
            "is_current": bool(self.is_current),
        }


class TeamSeasonStats(Base):
    """
    球队赛季统计表
    
    存储每个球队在每个赛季每轮的详细统计数据
    """
    __tablename__ = "team_season_stats"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # 标识
    league_code = Column(String(20), nullable=False, comment="联赛代码")
    season = Column(String(20), nullable=False, comment="赛季")
    team_name = Column(String(100), nullable=False, comment="球队名称")
    round_number = Column(Integer, default=0, comment="轮次")
    
    # 积分榜数据
    position = Column(Integer, default=0, comment="联赛排名")
    points = Column(Integer, default=0, comment="积分")
    
    # 比赛统计
    played = Column(Integer, default=0, comment="已赛场次")
    wins = Column(Integer, default=0, comment="胜场")
    draws = Column(Integer, default=0, comment="平场")
    losses = Column(Integer, default=0, comment="负场")
    
    # 进球统计
    goals_for = Column(Integer, default=0, comment="进球")
    goals_against = Column(Integer, default=0, comment="失球")
    goal_diff = Column(Integer, default=0, comment="净胜球")
    
    # 主客场统计
    home_played = Column(Integer, default=0, comment="主场场次")
    home_wins = Column(Integer, default=0, comment="主场胜")
    home_draws = Column(Integer, default=0, comment="主场平")
    home_losses = Column(Integer, default=0, comment="主场负")
    home_goals_for = Column(Integer, default=0, comment="主场进球")
    home_goals_against = Column(Integer, default=0, comment="主场失球")
    
    away_played = Column(Integer, default=0, comment="客场场次")
    away_wins = Column(Integer, default=0, comment="客场胜")
    away_draws = Column(Integer, default=0, comment="客场平")
    away_losses = Column(Integer, default=0, comment="客场负")
    away_goals_for = Column(Integer, default=0, comment="客场进球")
    away_goals_against = Column(Integer, default=0, comment="客场失球")
    
    # Elo数据
    elo_rating = Column(Float, default=1500.0, comment="当前Elo")
    elo_initial = Column(Float, default=1500.0, comment="初始Elo")
    
    # 时间戳
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint('league_code', 'season', 'round_number', 'team_name', name='uq_team_season_round'),
        Index('idx_team_season_league', 'league_code', 'season'),
        Index('idx_team_season_position', 'league_code', 'season', 'round_number', 'position'),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "league_code": self.league_code,
            "season": self.season,
            "round_number": self.round_number,
            "team_name": self.team_name,
            "position": self.position,
            "points": self.points,
            "played": self.played,
            "wins": self.wins,
            "draws": self.draws,
            "losses": self.losses,
            "goals_for": self.goals_for,
            "goals_against": self.goals_against,
            "goal_diff": self.goal_diff,
            "home_record": {
                "played": self.home_played,
                "wins": self.home_wins,
                "draws": self.home_draws,
                "losses": self.home_losses,
                "goals_for": self.home_goals_for,
                "goals_against": self.home_goals_against,
            },
            "away_record": {
                "played": self.away_played,
                "wins": self.away_wins,
                "draws": self.away_draws,
                "losses": self.away_losses,
                "goals_for": self.away_goals_for,
                "goals_against": self.away_goals_against,
            },
            "elo_rating": self.elo_rating,
            "elo_initial": self.elo_initial,
        }


class LeagueMatch(Base):
    """
    联赛比赛表
    
    存储联赛比赛详情（用于数据中心展示）
    """
    __tablename__ = "league_match"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # 比赛标识
    match_id = Column(String(50), unique=True, comment="比赛唯一ID")
    league_code = Column(String(20), nullable=False, comment="联赛代码")
    season = Column(String(20), nullable=False, comment="赛季")
    
    # 轮次信息
    round_number = Column(Integer, default=0, comment="轮次")
    round_name = Column(String(50), comment="轮次名称")
    
    # 球队信息
    home_team = Column(String(100), nullable=False, comment="主队")
    away_team = Column(String(100), nullable=False, comment="客队")
    
    # 比分（已完成比赛）
    home_score = Column(Integer, nullable=True, comment="主队进球")
    away_score = Column(Integer, nullable=True, comment="客队进球")
    
    # 比赛时间
    match_date = Column(DateTime(timezone=True), nullable=False, comment="比赛日期时间")
    
    # 状态
    status = Column(String(20), default='scheduled', comment="状态: scheduled/playing/finished/cancelled")
    
    # 赔率数据（JSON格式）
    odds_data = Column(Text, comment="赔率数据JSON")
    
    # 比赛事件（角球、黄红牌等）
    events = Column(Text, comment="比赛事件JSON")
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    __table_args__ = (
        Index('idx_league_match_code_season', 'league_code', 'season'),
        Index('idx_league_match_round', 'league_code', 'season', 'round_number'),
        Index('idx_league_match_date', 'match_date'),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "match_id": self.match_id,
            "league_code": self.league_code,
            "season": self.season,
            "round_number": self.round_number,
            "round_name": self.round_name,
            "home_team": self.home_team,
            "away_team": self.away_team,
            "home_score": self.home_score,
            "away_score": self.away_score,
            "match_date": self.match_date.isoformat() if self.match_date else None,
            "status": self.status,
            "result": self._get_result() if self.status == 'finished' else None,
        }
    
    def _get_result(self):
        """获取比赛结果"""
        if self.home_score is None or self.away_score is None:
            return None
        if self.home_score > self.away_score:
            return "home_win"
        elif self.home_score < self.away_score:
            return "away_win"
        else:
            return "draw"


class LeagueStats(Base):
    """
    联赛整体统计表
    
    存储联赛的整体统计数据
    """
    __tablename__ = "league_stats"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # 标识
    league_code = Column(String(20), nullable=False, comment="联赛代码")
    season = Column(String(20), nullable=False, comment="赛季")
    
    # 比赛统计
    total_matches = Column(Integer, default=0, comment="总比赛数")
    total_goals = Column(Integer, default=0, comment="总进球数")
    avg_goals = Column(Float, default=0.0, comment="场均进球")
    
    # 胜平负统计
    home_wins = Column(Integer, default=0, comment="主队获胜")
    draws = Column(Integer, default=0, comment="平局")
    away_wins = Column(Integer, default=0, comment="客队获胜")
    
    # 胜平负比例
    home_win_rate = Column(Float, default=0.0, comment="主队胜率")
    draw_rate = Column(Float, default=0.0, comment="平局率")
    away_win_rate = Column(Float, default=0.0, comment="客队胜率")
    
    # 大小球统计
    over_25_rate = Column(Float, default=0.0, comment="大2.5球率")
    under_25_rate = Column(Float, default=0.0, comment="小2.5球率")
    
    # 时间戳
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint('league_code', 'season', name='uq_league_stats'),
        Index('idx_league_stats_code', 'league_code'),
    )

    def to_dict(self):
        return {
            "league_code": self.league_code,
            "season": self.season,
            "total_matches": self.total_matches,
            "total_goals": self.total_goals,
            "avg_goals": round(self.avg_goals, 2),
            "result_stats": {
                "home_wins": self.home_wins,
                "draws": self.draws,
                "away_wins": self.away_wins,
                "home_win_rate": round(self.home_win_rate, 2),
                "draw_rate": round(self.draw_rate, 2),
                "away_win_rate": round(self.away_win_rate, 2),
            },
            "over_under_stats": {
                "over_25_rate": round(self.over_25_rate, 2),
                "under_25_rate": round(self.under_25_rate, 2),
            },
        }
