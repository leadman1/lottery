"""
采集日志模型 - 持久化存储采集记录
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, JSON
from sqlalchemy.sql import func
from app.database import Base


class CollectionLog(Base):
    """采集日志表"""
    __tablename__ = "collection_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    log_type = Column(String(20), nullable=False, comment="日志类型: fetch/daily_fetch/results")
    target_date = Column(String(20), comment="目标日期")
    success = Column(Boolean, default=True, comment="是否成功")
    total_matches = Column(Integer, default=0, comment="总比赛数")
    new_matches = Column(Integer, default=0, comment="新增比赛数")
    updated_matches = Column(Integer, default=0, comment="更新比赛数")
    odds_count = Column(Integer, default=0, comment="赔率数量")
    detail_stats = Column(JSON, comment="详细统计")
    message = Column(String(500), comment="日志消息")
    elapsed_seconds = Column(Float, comment="耗时(秒)")
    triggered_by = Column(String(20), default="manual", comment="触发方式: manual/scheduler")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
