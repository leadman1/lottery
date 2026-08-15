# -*- coding: utf-8 -*-
"""直接测试 collect_candidates"""
import sys
sys.path.insert(0, r'e:\AI编程\彩票系统V1.0（qoder）\backend')

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.services.value_double import ValueDoubleService

engine = create_engine('sqlite:///football_prediction_v2.db')
Session = sessionmaker(bind=engine)
db = Session()

service = ValueDoubleService()

# 测试获取今天期次
period = service._get_current_period(db)
print(f'今天期次: {period}')

# 测试收集候选
candidates = service.collect_candidates(db)
print(f'候选数量: {len(candidates)}')

if candidates:
    print('\n前3条:')
    for i, c in enumerate(candidates[:3]):
        print(f'  {i+1}. {c.home_team} vs {c.away_team}')

db.close()
