"""联赛参数配置数据模型"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Text
from sqlalchemy.sql import func
import json
from app.database import Base


class LeagueConfig(Base):
    """联赛预测参数配置（持久化到数据库）"""
    __tablename__ = "league_configs"

    id = Column(Integer, primary_key=True, index=True)
    league_code = Column(String(50), unique=True, nullable=False, index=True)
    league_name = Column(String(100), nullable=False)
    
    # ============ 因子权重 ============
    weight_elo = Column(Float, default=0.25)
    weight_odds = Column(Float, default=0.20)
    weight_form = Column(Float, default=0.30)
    weight_h2h = Column(Float, default=0.10)
    weight_injury = Column(Float, default=0.10)
    weight_league = Column(Float, default=0.05)
    
    # ============ 主场优势 ============
    home_advantage = Column(Float, default=1.10)
    home_win_baseline = Column(Float, default=0.42)
    away_win_baseline = Column(Float, default=0.30)
    draw_baseline = Column(Float, default=0.28)
    
    # ============ 平局修正 ============
    draw_delta = Column(Float, default=0.04)
    draw_max = Column(Float, default=0.35)
    draw_min = Column(Float, default=0.15)
    
    # ============ 置信度门禁 ============
    confidence_threshold = Column(Float, default=0.45)
    min_prob_diff = Column(Float, default=0.08)
    strong_recommend_threshold = Column(Float, default=0.55)
    
    # ============ 价值发现 ============
    discovery_threshold = Column(Float, default=0.05)
    value_odds_min = Column(Float, default=1.80)
    value_odds_max = Column(Float, default=5.00)
    
    # ============ 泊松参数 ============
    poisson_lambda_cap = Column(Float, default=2.5)
    poisson_home_boost = Column(Float, default=1.10)
    
    # ============ 近况参数 ============
    form_window = Column(Integer, default=5)
    form_decay = Column(Float, default=0.85)
    form_away_discount = Column(Float, default=0.90)
    
    # ============ 冷门发现规则 (JSON格式) ============
    value_bet_rules = Column(Text, default='[]')      # 价值投注规则
    cold_surprise_rules = Column(Text, default='[]')  # 冷门发现规则
    trap_rules = Column(Text, default='[]')           # 赔率陷阱规则
    
    # ============ 分析开关 ============
    enable_cold_surprise = Column(Integer, default=1)  # 启用冷门发现
    enable_value_bet = Column(Integer, default=1)      # 启用价值投注分析
    enable_trap_detection = Column(Integer, default=1) # 启用陷阱检测
    
    # ============ 元数据 ============
    is_custom = Column(Integer, default=0)  # 0=系统预设, 1=用户自定义
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    def get_value_bet_rules(self):
        """解析价值投注规则"""
        try:
            return json.loads(self.value_bet_rules) if self.value_bet_rules else []
        except:
            return []
    
    def get_cold_surprise_rules(self):
        """解析冷门发现规则"""
        try:
            return json.loads(self.cold_surprise_rules) if self.cold_surprise_rules else []
        except:
            return []
    
    def get_trap_rules(self):
        """解析赔率陷阱规则"""
        try:
            return json.loads(self.trap_rules) if self.trap_rules else []
        except:
            return []
