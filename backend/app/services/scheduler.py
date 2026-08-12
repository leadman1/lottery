"""
定时任务调度器
使用 APScheduler 实现每日定时抓取竞彩数据

功能:
1. 每日定时抓取竞彩比赛数据
2. 每日定时抓取赛果数据（标记预测结果）
3. 记录任务执行日志（持久化到数据库）
"""

import logging
from datetime import datetime, date, timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import settings
from app.database import SessionLocal
from app.services.jingcai_scraper import JingcaiScraper
from app.models.collection_log import CollectionLog

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler(timezone="Asia/Shanghai")

# 内存缓存（仅用于API响应，快速返回）
_memory_fetch_cache: list[dict] = []
_memory_results_cache: list[dict] = []
MAX_HISTORY = 20

# 动态配置的赛果采集时间（默认使用配置值）
_results_hour = settings.RESULTS_HOUR
_results_minute = settings.RESULTS_MINUTE
_results_enabled = settings.RESULTS_ENABLED


def _save_collection_log(log_type: str, result: dict, triggered_by: str = "manual"):
    """保存采集日志到数据库"""
    db = SessionLocal()
    try:
        log = CollectionLog(
            log_type=log_type,
            target_date=result.get("date"),
            success=result.get("success", True),
            total_matches=result.get("total", 0),
            new_matches=result.get("new", 0),
            updated_matches=result.get("updated", 0),
            odds_count=result.get("odds_new", 0) + result.get("odds_updated", 0),
            detail_stats=result.get("detail_stats"),
            message=result.get("message", ""),
            elapsed_seconds=result.get("elapsed_seconds", 0),
            triggered_by=triggered_by,
        )
        db.add(log)
        db.commit()
        
        # 更新内存缓存
        log_dict = {
            "id": log.id,
            "date": log.target_date,
            "success": log.success,
            "total": log.total_matches,
            "new": log.new_matches,
            "updated": log.updated_matches,
            "odds_new": log.odds_count,
            "message": log.message,
            "elapsed_seconds": log.elapsed_seconds,
            "triggered_by": log.triggered_by,
            "detail_stats": log.detail_stats,
        }
        
        if log_type == "daily_fetch":
            _memory_fetch_cache.insert(0, log_dict)
            if len(_memory_fetch_cache) > MAX_HISTORY:
                _memory_fetch_cache.pop()
        else:
            _memory_results_cache.insert(0, log_dict)
            if len(_memory_results_cache) > MAX_HISTORY:
                _memory_results_cache.pop()
                
    except Exception as e:
        logger.error(f"保存采集日志失败: {e}")
    finally:
        db.close()


def _load_history_from_db():
    """从数据库加载历史记录到内存缓存"""
    db = SessionLocal()
    try:
        # 加载采集历史
        logs = db.query(CollectionLog).filter(
            CollectionLog.log_type == "daily_fetch"
        ).order_by(CollectionLog.created_at.desc()).limit(MAX_HISTORY).all()
        
        global _memory_fetch_cache, _memory_results_cache
        _memory_fetch_cache = [{
            "id": log.id,
            "date": log.target_date,
            "success": log.success,
            "total": log.total_matches,
            "new": log.new_matches,
            "updated": log.updated_matches,
            "odds_new": log.odds_count,
            "message": log.message,
            "elapsed_seconds": log.elapsed_seconds,
            "triggered_by": log.triggered_by,
            "detail_stats": log.detail_stats,
        } for log in logs]
        
        # 加载赛果历史
        logs = db.query(CollectionLog).filter(
            CollectionLog.log_type == "results"
        ).order_by(CollectionLog.created_at.desc()).limit(MAX_HISTORY).all()
        
        _memory_results_cache = [{
            "id": log.id,
            "date": log.target_date,
            "success": log.success,
            "total": log.total_matches,
            "new": log.new_matches,
            "updated": log.updated_matches,
            "odds_new": log.odds_count,
            "message": log.message,
            "elapsed_seconds": log.elapsed_seconds,
            "triggered_by": log.triggered_by,
            "detail_stats": log.detail_stats,
        } for log in logs]
        
        logger.info(f"从数据库加载了 {len(_memory_fetch_cache)} 条采集历史, {len(_memory_results_cache)} 条赛果历史")
        
    except Exception as e:
        logger.error(f"从数据库加载历史记录失败: {e}")
    finally:
        db.close()


async def daily_fetch_job():
    """每日竞彩比赛数据采集任务"""
    start_time = datetime.now()
    logger.info(f"[定时任务] 开始执行每日竞彩采集 @ {start_time}")

    db = SessionLocal()
    try:
        scraper = JingcaiScraper()
        result = await scraper.run_daily_collection(db)
        await scraper.close()

        # 保存到数据库
        _save_collection_log("daily_fetch", result, "scheduler")

        logger.info(f"[定时任务] 采集完成: {result.get('message', '')}")
    except Exception as e:
        logger.error(f"[定时任务] 采集失败: {e}", exc_info=True)
        error_record = {
            "success": False,
            "message": str(e),
            "date": date.today().isoformat(),
        }
        _save_collection_log("daily_fetch", error_record, "scheduler")
    finally:
        db.close()


async def daily_results_job():
    """每日赛果采集任务（自动采集前一天的赛果）"""
    global _results_enabled
    if not _results_enabled:
        logger.info("[定时任务] 赛果采集已禁用，跳过")
        return
    
    start_time = datetime.now()
    target_date = date.today() - timedelta(days=1)  # 默认采集前一天
    logger.info(f"[定时任务] 开始执行赛果采集 @ {start_time}, 目标日期: {target_date}")

    db = SessionLocal()
    try:
        scraper = JingcaiScraper()
        result = await scraper.update_match_results(db, target_date)
        await scraper.close()

        # 保存到数据库
        result["date"] = target_date.isoformat()
        _save_collection_log("results", result, "scheduler")

        logger.info(f"[定时任务] 赛果采集完成: {result.get('message', '')}")
    except Exception as e:
        logger.error(f"[定时任务] 赛果采集失败: {e}", exc_info=True)
        error_record = {
            "success": False,
            "message": str(e),
            "date": target_date.isoformat(),
        }
        _save_collection_log("results", error_record, "scheduler")
    finally:
        db.close()


def start_scheduler():
    """启动定时调度器"""
    global _results_hour, _results_minute, _results_enabled
    
    # 每日定时采集竞彩比赛
    scheduler.add_job(
        daily_fetch_job,
        trigger=CronTrigger(
            hour=settings.FETCH_HOUR,
            minute=settings.FETCH_MINUTE,
        ),
        id="daily_jingcai_fetch",
        name="每日竞彩数据抓取",
        replace_existing=True,
    )

    # 每日定时采集赛果（仅当启用时）
    if _results_enabled:
        scheduler.add_job(
            daily_results_job,
            trigger=CronTrigger(
                hour=_results_hour,
                minute=_results_minute,
            ),
            id="daily_results_fetch",
            name="每日赛果抓取",
            replace_existing=True,
        )
        logger.info(
            f"赛果定时采集已启用 - 每日 {_results_hour:02d}:{_results_minute:02d} 自动采集赛果"
        )

    # 启动前从数据库加载历史记录
    _load_history_from_db()
    scheduler.start()
    logger.info(
        f"定时调度器已启动 - 每日 {settings.FETCH_HOUR:02d}:{settings.FETCH_MINUTE:02d} 自动采集竞彩数据"
    )


def stop_scheduler():
    """停止定时调度器"""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("定时调度器已停止")


def get_scheduler_info() -> dict:
    """获取调度器状态信息"""
    jobs = scheduler.get_jobs()
    return {
        "running": scheduler.running,
        "jobs": [
            {
                "id": job.id,
                "name": job.name,
                "next_run_time": str(job.next_run_time) if job.next_run_time else None,
                "trigger": str(job.trigger),
            }
            for job in jobs
        ],
        "fetch_history": _memory_fetch_cache[:10],
        "results_history": _memory_results_cache[:10],
        "results_config": {
            "enabled": _results_enabled,
            "hour": _results_hour,
            "minute": _results_minute,
        },
    }


def get_collection_history() -> list[dict]:
    """获取采集历史记录"""
    return _memory_fetch_cache


def get_results_history() -> list[dict]:
    """获取赛果采集历史记录"""
    return _memory_results_cache


def update_results_schedule(enabled: bool, hour: int, minute: int) -> dict:
    """更新赛果采集定时任务配置"""
    global _results_hour, _results_minute, _results_enabled
    
    _results_enabled = enabled
    _results_hour = hour
    _results_minute = minute
    
    # 移除旧任务
    for job in scheduler.get_jobs():
        if job.id == "daily_results_fetch":
            scheduler.remove_job("daily_results_fetch")
    
    # 如果启用则添加新任务
    if enabled:
        scheduler.add_job(
            daily_results_job,
            trigger=CronTrigger(hour=hour, minute=minute),
            id="daily_results_fetch",
            name="每日赛果抓取",
            replace_existing=True,
        )
        msg = f"赛果定时采集已更新 - 每日 {hour:02d}:{minute:02d}"
    else:
        msg = "赛果定时采集已禁用"
    
    return {
        "success": True,
        "enabled": enabled,
        "hour": hour,
        "minute": minute,
        "message": msg,
    }
