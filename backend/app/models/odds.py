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


class PredictionAnalysis(Base):
    """
    预测分析完整记录表
    
    记录每场比赛的完整预测分析过程，方便后期调用和追溯。
    包含所有因子输入、中间计算、最终结果。
    """
    __tablename__ = "prediction_analysis"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False, index=True, comment="比赛ID")
    
    # ============ 基本信息 ============
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="分析时间")
    model_version = Column(String(20), default="v2.0", comment="模型版本")
    league_code = Column(String(20), comment="联赛代码")
    
    # ============ 参赛球队 ============
    home_team = Column(String(100), comment="主队名称")
    away_team = Column(String(100), comment="客队名称")
    
    # ============ ELO因子数据 ============
    elo_home = Column(Float, comment="主队ELO评分")
    elo_away = Column(Float, comment="客队ELO评分")
    elo_prob_home = Column(Float, comment="ELO主胜概率")
    elo_prob_draw = Column(Float, comment="ELO平局概率")
    elo_prob_away = Column(Float, comment="ELO客胜概率")
    elo_prob_source = Column(String(50), comment="ELO数据来源")
    
    # ============ 赔率因子数据 ============
    odds_home = Column(Float, comment="主胜赔率")
    odds_draw = Column(Float, comment="平局赔率")
    odds_away = Column(Float, comment="客胜赔率")
    odds_prob_home = Column(Float, comment="赔率主胜概率(隐含)")
    odds_prob_draw = Column(Float, comment="赔率平局概率(隐含)")
    odds_prob_away = Column(Float, comment="赔率客胜概率(隐含)")
    odds_prob_deviation = Column(Float, comment="赔率偏差值")
    
    # ============ 近况因子数据 ============
    form_home_score = Column(Float, comment="主队近况积分")
    form_away_score = Column(Float, comment="客队近况积分")
    form_home_records = Column(JSON, comment="主队近5场记录")
    form_away_records = Column(JSON, comment="客队近5场记录")
    form_prob_home = Column(Float, comment="近况主胜概率")
    form_prob_draw = Column(Float, comment="近况平局概率")
    form_prob_away = Column(Float, comment="近况客胜概率")
    
    # ============ 交锋因子数据 ============
    h2h_records = Column(JSON, comment="交锋记录列表")
    h2h_home_wins = Column(Integer, comment="主队交锋胜场")
    h2h_draws = Column(Integer, comment="交锋平局场")
    h2h_away_wins = Column(Integer, comment="客队交锋胜场")
    h2h_prob_home = Column(Float, comment="交锋主胜概率")
    h2h_prob_draw = Column(Float, comment="交锋平局概率")
    h2h_prob_away = Column(Float, comment="交锋客胜概率")
    
    # ============ 伤停因子数据 ============
    injury_home = Column(JSON, comment="主队伤停球员")
    injury_away = Column(JSON, comment="客队伤停球员")
    injury_home_penalty = Column(Float, comment="主队伤停惩罚值")
    injury_away_penalty = Column(Float, comment="客队伤停惩罚值")
    
    # ============ 联赛特性 ============
    league_home_baseline = Column(Float, comment="联赛主胜基线")
    league_draw_baseline = Column(Float, comment="联赛平局基线")
    league_away_baseline = Column(Float, comment="联赛客胜基线")
    league_home_advantage = Column(Float, comment="联赛主场优势系数")
    
    # ============ 因子权重 ============
    weight_elo = Column(Float, comment="ELO权重")
    weight_odds = Column(Float, comment="赔率权重")
    weight_form = Column(Float, comment="近况权重")
    weight_h2h = Column(Float, comment="交锋权重")
    weight_injury = Column(Float, comment="伤停权重")
    weight_league = Column(Float, comment="联赛特性权重")
    
    # ============ 最终预测结果 ============
    final_prob_home = Column(Float, comment="融合后主胜概率")
    final_prob_draw = Column(Float, comment="融合后平局概率")
    final_prob_away = Column(Float, comment="融合后客胜概率")
    
    # ============ 置信度 ============
    confidence = Column(Float, comment="置信度")
    prob_diff = Column(Float, comment="概率差(第一名-第二名)")
    factor_agreement = Column(Float, comment="因子一致性")
    confidence_pass = Column(Integer, default=0, comment="是否通过置信度门禁")
    
    # ============ 推荐结论 ============
    recommendation = Column(String(100), comment="推荐结论")
    recommendation_level = Column(String(20), comment="推荐级别: strong/recommend/cautious/watch")
    
    # ============ 价值发现 ============
    is_discovery = Column(Integer, default=0, comment="是否价值发现")
    discovery_direction = Column(String(10), comment="发现方向: home/draw/away")
    discovery_deviation = Column(Float, comment="发现偏差值")
    discovery_odds = Column(Float, comment="发现赔率")
    discovery_prob = Column(Float, comment="发现模型概率")
    
    # ============ 比分预测 ============
    predicted_score = Column(String(10), comment="预测比分")
    predicted_home_goals = Column(Float, comment="预测主队进球")
    predicted_away_goals = Column(Float, comment="预测客队进球")
    over_2_5_prob = Column(Float, comment="大2.5球概率")
    
    # ============ 赛果与命中 ============
    actual_score_home = Column(Integer, comment="实际主队进球")
    actual_score_away = Column(Integer, comment="实际客队进球")
    actual_result = Column(String(10), comment="实际结果: home/draw/away")
    is_correct = Column(Integer, default=None, comment="是否命中: 1/0/null")
    analysis_updated_at = Column(DateTime(timezone=True), comment="分析更新时间")
    
    # 关系
    match = relationship("Match", backref=backref("prediction_analysis", uselist=False))

