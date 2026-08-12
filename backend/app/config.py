from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """应用配置"""
    APP_NAME: str = "足球彩票预测系统"
    DEBUG: bool = True
    API_PREFIX: str = "/api"

    # 数据库 (默认使用 SQLite，生产环境可切换 PostgreSQL)
    DATABASE_URL: str = "sqlite:///./football_prediction_v2.db"

    # 外部足球数据 API（API-Football）
    FOOTBALL_API_KEY: Optional[str] = None
    FOOTBALL_API_URL: str = "https://v3.football.api-sports.io"

    # 竞彩抓取配置
    FETCH_HOUR: int = 8          # 每天几点抓取比赛数据（24小时制）
    FETCH_MINUTE: int = 0        # 分钟
    FETCH_LEAGUES: str = "39,140,78,135,61"  # 默认联赛ID：英超,西甲,德甲,意甲,法甲

    # 赛果采集配置
    RESULTS_HOUR: int = 9        # 每天几点抓取赛果（比赛结束后第二天）
    RESULTS_MINUTE: int = 30     # 分钟
    RESULTS_ENABLED: bool = True # 是否启用定时赛果采集

    class Config:
        env_file = ".env"


settings = Settings()
