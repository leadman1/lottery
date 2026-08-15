import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine, Base
from app.routers import team, match, prediction, fetch, kleague, elo, bet_slip, history, league_config, analyzer, parlay, parlay_records, elo_management, backtest, daily_parlay, value_double, value_double_v2, value_double_history, elo_system, team_elo_v2, league_data, git_backup, data_import, double_parlay
from app.services.scheduler import start_scheduler, stop_scheduler

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时：创建数据库表 + 启动定时调度器
    logger.info("正在初始化数据库...")
    Base.metadata.create_all(bind=engine)

    logger.info("正在启动定时调度器...")
    start_scheduler()

    yield

    # 关闭时：停止调度器
    logger.info("正在停止定时调度器...")
    stop_scheduler()


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5177", "http://localhost:5174", "http://localhost:3000", "http://127.0.0.1:5177", "http://127.0.0.1:5174", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(team.router, prefix=settings.API_PREFIX)
app.include_router(match.router, prefix=settings.API_PREFIX)
app.include_router(prediction.router, prefix=settings.API_PREFIX)
app.include_router(fetch.router, prefix=settings.API_PREFIX)
app.include_router(kleague.router, prefix=settings.API_PREFIX)
app.include_router(elo.router, prefix=settings.API_PREFIX)
app.include_router(bet_slip.router, prefix=settings.API_PREFIX)
app.include_router(history.router, prefix=settings.API_PREFIX)
app.include_router(league_config.router, prefix=settings.API_PREFIX)
app.include_router(analyzer.router, prefix=settings.API_PREFIX)
app.include_router(parlay.router, prefix=settings.API_PREFIX)
app.include_router(parlay_records.router, prefix=settings.API_PREFIX)
app.include_router(elo_management.router, prefix=settings.API_PREFIX)
app.include_router(backtest.router, prefix=settings.API_PREFIX)
app.include_router(daily_parlay.router, prefix=settings.API_PREFIX)
app.include_router(value_double.router, prefix=settings.API_PREFIX)
app.include_router(value_double_v2.router, prefix=settings.API_PREFIX)
app.include_router(value_double_history.router, prefix=settings.API_PREFIX)
app.include_router(elo_system.router, prefix=settings.API_PREFIX)
app.include_router(team_elo_v2.router, prefix=settings.API_PREFIX)
app.include_router(league_data.router, prefix=settings.API_PREFIX)
app.include_router(git_backup.router, prefix=settings.API_PREFIX)
app.include_router(data_import.router, prefix=settings.API_PREFIX)
app.include_router(double_parlay.router, prefix=settings.API_PREFIX)


@app.get("/")
def root():
    return {
        "message": settings.APP_NAME,
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {"status": "ok"}
