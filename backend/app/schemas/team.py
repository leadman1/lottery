from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class TeamBase(BaseModel):
    name: str
    short_name: Optional[str] = None
    logo_url: Optional[str] = None
    league: str
    country: Optional[str] = None


class TeamCreate(TeamBase):
    pass


class TeamUpdate(BaseModel):
    name: Optional[str] = None
    short_name: Optional[str] = None
    logo_url: Optional[str] = None
    league: Optional[str] = None
    country: Optional[str] = None
    elo_rating: Optional[float] = None
    attack_strength: Optional[float] = None
    defense_strength: Optional[float] = None


class TeamResponse(TeamBase):
    id: int
    elo_rating: float
    attack_strength: Optional[float] = None
    defense_strength: Optional[float] = None
    home_advantage: float
    created_at: datetime

    class Config:
        from_attributes = True
