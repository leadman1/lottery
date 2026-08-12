"""
Pytest 配置文件
提供测试所需的 fixtures 和数据库配置
"""
import os
import sys
import pytest

# 确保项目根目录在 Python 路径中
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 使用测试数据库
os.environ["DATABASE_URL"] = "sqlite:///test_football.db"


@pytest.fixture(scope="function")
def test_db():
    """
    创建测试用内存数据库
    每个测试函数使用独立的数据库实例
    """
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.database import Base
    from app.models import team, odds

    # 创建内存数据库
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})

    # 创建所有表
    Base.metadata.create_all(bind=engine)

    # 创建会话
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()
        # 清理数据库
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def sample_team():
    """创建示例球队对象"""
    from app.models.team import Team
    from datetime import datetime

    team = Team(
        id=1,
        name="Test Team",
        league="K1",
        elo_rating=1500.0,
        elo_season="2026",
        elo_updated_at=datetime.now(),
        elo_source="test",
    )
    return team


@pytest.fixture
def sample_teams(test_db):
    """创建示例球队对（主队和客队）"""
    from app.models.team import Team
    from datetime import datetime

    home = Team(
        id=1,
        name="Home FC",
        league="K1",
        elo_rating=1550.0,
        elo_season="2026",
        elo_updated_at=datetime.now(),
        elo_source="test",
    )
    away = Team(
        id=2,
        name="Away United",
        league="K1",
        elo_rating=1480.0,
        elo_season="2026",
        elo_updated_at=datetime.now(),
        elo_source="test",
    )
    test_db.add(home)
    test_db.add(away)
    test_db.commit()
    return home, away


@pytest.fixture
def sample_match(test_db, sample_teams):
    """创建示例比赛"""
    from app.models.team import Match, MatchStatus
    from datetime import datetime

    home, away = sample_teams
    match = Match(
        id=1,
        league="K1",
        season="2026",
        round="Round 1",
        home_team_id=home.id,
        away_team_id=away.id,
        match_time=datetime(2026, 8, 10, 15, 0),
        status=MatchStatus.SCHEDULED,
    )
    test_db.add(match)
    test_db.commit()
    return match


@pytest.fixture
def sample_odds(test_db, sample_match):
    """创建示例赔率数据"""
    from app.models.odds import Odds

    odds = Odds(
        id=1,
        match_id=sample_match.id,
        bookmaker="Test Bookmaker",
        home_win=2.0,
        draw=3.2,
        away_win=3.5,
        handicap=-0.5,
        handicap_home=1.95,
        handicap_draw=3.3,
        handicap_away=3.6,
    )
    test_db.add(odds)
    test_db.commit()
    return odds
