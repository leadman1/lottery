from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class MatchBase(BaseModel):
    league: str
    season: Optional[str] = None
    round: Optional[str] = None
    home_team_id: Optional[int] = None
    away_team_id: Optional[int] = None
    match_time: Optional[datetime] = None
    venue: Optional[str] = None


class MatchCreate(MatchBase):
    pass


class MatchResult(BaseModel):
    home_score: int
    away_score: int


class MatchResponse(MatchBase):
    id: int
    status: str
    home_score: Optional[int] = None
    away_score: Optional[int] = None
    created_at: Optional[datetime] = None
    home_team: Optional[str] = None  # 球队名称
    away_team: Optional[str] = None  # 球队名称
    odds_summary: Optional[dict] = None  # 赔率摘要
    injury_count: Optional[int] = 0  # 伤停人数

    class Config:
        from_attributes = True


class OddsResponse(BaseModel):
    id: int
    match_id: int
    bookmaker: str
    home_win: float
    draw: float
    away_win: float
    over_2_5: Optional[float] = None
    under_2_5: Optional[float] = None
    handicap: Optional[float] = None
    fetched_at: datetime

    class Config:
        from_attributes = True


class PredictionResponse(BaseModel):
    id: int
    match_id: int
    model_version: str
    home_win_prob: float
    draw_prob: float
    away_win_prob: float
    predicted_home_score: Optional[float] = None
    predicted_away_score: Optional[float] = None
    over_2_5_prob: Optional[float] = None
    confidence: Optional[float] = None
    recommendation: Optional[str] = None
    is_correct: Optional[bool] = None
    created_at: datetime

    class Config:
        from_attributes = True
