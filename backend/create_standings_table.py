# -*- coding: utf-8 -*-
"""创建team_season_stats表"""
import sys
sys.path.insert(0, '.')

from app.database import engine
from app.models.league_data_models import Base

# 创建表
Base.metadata.create_all(engine)
print("team_season_stats 表已创建!")
