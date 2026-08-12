"""
过滤器插件
"""
# 导入所有过滤器以触发注册
from app.services.backtest.plugins.filters.confidence import *
from app.services.backtest.plugins.filters.odds_range import *
from app.services.backtest.plugins.filters.value_bet import *
from app.services.backtest.plugins.filters.cold_surprise import *
