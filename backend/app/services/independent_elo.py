"""
独立Elo评分系统 - 核心计算器

基于联赛内部历史战绩计算Elo评分
"""
import math
from typing import Dict, Tuple, Optional, List
from datetime import datetime, date
from sqlalchemy.orm import Session

from app.models.league_elo import LeagueElo, LeagueEloHistory, LeagueEloConfig


class IndependentEloCalculator:
    """
    独立Elo计算器
    
    核心功能：
    1. 计算预期胜率
    2. 更新Elo评分
    3. 计算胜平负概率
    """
    
    # 默认参数
    DEFAULT_INITIAL_ELO = 1500.0
    DEFAULT_K_VALUE = 32.0
    DEFAULT_HOME_ADVANTAGE = 65.0
    DEFAULT_FLOOR = 1000.0
    DEFAULT_CEILING = 2000.0
    
    # 平局概率模型默认参数（随两队 elo 差距指数衰减）
    DEFAULT_DRAW_BASE = 0.27     # 势均力敌时的基础平局率
    DEFAULT_DRAW_SCALE = 400.0   # elo 差距越大平局率越低（衰减尺度）
    DEFAULT_DRAW_MIN = 0.10
    DEFAULT_DRAW_MAX = 0.33
    
    def __init__(self, db: Session, league_code: str, league_name: str = None):
        self.db = db
        self.league_code = league_code
        self.league_name = league_name
        
        # 从配置获取参数
        config = self._get_config()
        if config:
            self.initial_elo = config.initial_elo
            self.k_value = config.k_value
            self.home_advantage = config.home_advantage
            self.rating_floor = config.rating_floor
            self.rating_ceiling = config.rating_ceiling
        else:
            self.initial_elo = self.DEFAULT_INITIAL_ELO
            self.k_value = self.DEFAULT_K_VALUE
            self.home_advantage = self.DEFAULT_HOME_ADVANTAGE
            self.rating_floor = self.DEFAULT_FLOOR
            self.rating_ceiling = self.DEFAULT_CEILING
    
    def _get_config(self) -> Optional[LeagueEloConfig]:
        """获取联赛配置"""
        return self.db.query(LeagueEloConfig).filter(
            LeagueEloConfig.league_code == self.league_code
        ).first()
    
    def _get_or_create_team(self, team_name: str, is_home: bool = True) -> LeagueElo:
        """获取或创建球队Elo记录"""
        team = self.db.query(LeagueElo).filter(
            LeagueElo.league_code == self.league_code,
            LeagueElo.team_name == team_name
        ).first()
        
        if not team:
            team = LeagueElo(
                league_code=self.league_code,
                league_name=self.league_name,
                team_name=team_name,
                elo_rating=self.initial_elo,
                elo_initial=self.initial_elo,
                k_value=self.k_value,
                home_advantage=self.home_advantage,
            )
            self.db.add(team)
            self.db.flush()
        
        return team
    
    def calculate_expected_score(self, home_elo: float, away_elo: float) -> Tuple[float, float, float]:
        """
        计算预期胜平负概率（基于Elo，含真实平局概率）
        
        Args:
            home_elo: 主队Elo
            away_elo: 客队Elo
        
        Returns:
            (home_win_prob, draw_prob, away_win_prob)，三者之和恒为 1
        """
        # 主场优势
        adjusted_home_elo = home_elo + self.home_advantage
        adjusted_away_elo = away_elo - self.home_advantage

        # 主/客胜率（标准Elo二项公式，两者之和恒为1）
        home_win_prob = 1.0 / (1.0 + 10.0 ** ((away_elo - adjusted_home_elo) / 400.0))
        away_win_prob = 1.0 / (1.0 + 10.0 ** ((home_elo - adjusted_away_elo) / 400.0))

        # 平局概率：两队实力越接近平局可能性越高，差距越大平局越低
        elo_gap = abs(home_elo - away_elo)
        draw_prob = self.DEFAULT_DRAW_BASE * math.exp(-elo_gap / self.DEFAULT_DRAW_SCALE)
        draw_prob = max(self.DEFAULT_DRAW_MIN, min(self.DEFAULT_DRAW_MAX, draw_prob))

        # 将胜率缩放到 (1 - draw_prob) 区间内，保证三者之和为 1
        total_win = home_win_prob + away_win_prob
        if total_win > 0:
            home_win_prob = (1.0 - draw_prob) * home_win_prob / total_win
            away_win_prob = (1.0 - draw_prob) * away_win_prob / total_win
        else:
            home_win_prob = (1.0 - draw_prob) / 2.0
            away_win_prob = (1.0 - draw_prob) / 2.0

        return home_win_prob, draw_prob, away_win_prob
    
    def calculate_elo_prob(self, home_team_name: str, away_team_name: str) -> Dict[str, float]:
        """
        计算两队交手的Elo概率
        
        Returns:
            {"home": 0.xx, "draw": 0.xx, "away": 0.xx}
        """
        home_team = self._get_or_create_team(home_team_name, is_home=True)
        away_team = self._get_or_create_team(away_team_name, is_home=False)
        
        home_prob, draw_prob, away_prob = self.calculate_expected_score(
            home_team.elo_rating,
            away_team.elo_rating
        )
        
        return {
            "home": round(home_prob, 4),
            "draw": round(draw_prob, 4),
            "away": round(away_prob, 4)
        }
    
    def update_elo_from_result(
        self,
        home_team_name: str,
        away_team_name: str,
        home_score: int,
        away_score: int,
        match_id: str = None,
        match_date: datetime = None
    ) -> Dict[str, dict]:
        """
        根据比赛结果更新Elo评分
        
        Args:
            home_team_name: 主队名称
            away_team_name: 客队名称
            home_score: 主队进球
            away_score: 客队进球
            match_id: 比赛ID（可选）
            match_date: 比赛日期（可选）
        
        Returns:
            {
                "home": {"elo_before": xx, "elo_after": xx, "change": xx},
                "away": {"elo_before": xx, "elo_after": xx, "change": xx}
            }
        """
        home_team = self._get_or_create_team(home_team_name, is_home=True)
        away_team = self._get_or_create_team(away_team_name, is_home=False)
        
        # 计算实际结果
        if home_score > away_score:
            home_result = 1.0
            away_result = 0.0
        elif home_score < away_score:
            home_result = 0.0
            away_result = 1.0
        else:
            home_result = 0.5
            away_result = 0.5
        
        # 计算预期结果（Elo概率）
        home_prob, draw_prob, away_prob = self.calculate_expected_score(
            home_team.elo_rating,
            away_team.elo_rating
        )
        
        # Elo变化 = K × (实际结果 - 预期结果)
        home_elo_change = self.k_value * (home_result - home_prob)
        away_elo_change = self.k_value * (away_result - away_prob)
        
        # 记录变化前
        home_elo_before = home_team.elo_rating
        away_elo_before = away_team.elo_rating
        
        # 更新Elo
        new_home_elo = home_team.elo_rating + home_elo_change
        new_away_elo = away_team.elo_rating + away_elo_change
        
        # 应用上下限
        new_home_elo = max(self.rating_floor, min(self.rating_ceiling, new_home_elo))
        new_away_elo = max(self.rating_floor, min(self.rating_ceiling, new_away_elo))
        
        home_team.elo_rating = new_home_elo
        away_team.elo_rating = new_away_elo
        
        # 更新统计
        home_team.match_count += 1
        away_team.match_count += 1
        home_team.home_match_count += 1
        
        if home_score > away_score:
            home_team.win_count += 1
            away_team.loss_count += 1
            home_team.home_win_count += 1
        elif home_score < away_score:
            home_team.loss_count += 1
            away_team.win_count += 1
        else:
            home_team.draw_count += 1
            away_team.draw_count += 1
        
        # 确保日期是datetime对象
        parsed_date = match_date
        if parsed_date:
            if isinstance(parsed_date, str):
                for fmt in ['%Y-%m-%d', '%Y/%m/%d', '%Y%m%d']:
                    try:
                        parsed_date = datetime.strptime(parsed_date, fmt)
                        break
                    except ValueError:
                        continue
                else:
                    parsed_date = datetime.now()
            elif isinstance(parsed_date, date) and not isinstance(parsed_date, datetime):
                parsed_date = datetime.combine(parsed_date, datetime.min.time())
        else:
            parsed_date = datetime.now()
        
        home_team.elo_updated_at = parsed_date
        away_team.elo_updated_at = parsed_date
        
        # 记录历史
        self._record_elo_history(
            team=home_team,
            elo_before=home_elo_before,
            elo_after=new_home_elo,
            elo_change=home_elo_change,
            match_id=match_id,
            match_date=match_date,
            is_home=True,
            opponent=away_team_name,
            opponent_elo_before=away_elo_before,
            actual_result=home_result,
            expected_result=home_prob
        )
        
        self._record_elo_history(
            team=away_team,
            elo_before=away_elo_before,
            elo_after=new_away_elo,
            elo_change=away_elo_change,
            match_id=match_id,
            match_date=match_date,
            is_home=False,
            opponent=home_team_name,
            opponent_elo_before=home_elo_before,
            actual_result=away_result,
            expected_result=away_prob
        )
        
        return {
            "home": {
                "elo_before": round(home_elo_before, 1),
                "elo_after": round(new_home_elo, 1),
                "change": round(home_elo_change, 1)
            },
            "away": {
                "elo_before": round(away_elo_before, 1),
                "elo_after": round(new_away_elo, 1),
                "change": round(away_elo_change, 1)
            }
        }
    
    def _record_elo_history(
        self,
        team: LeagueElo,
        elo_before: float,
        elo_after: float,
        elo_change: float,
        match_id: str,
        match_date: datetime,
        is_home: bool,
        opponent: str,
        opponent_elo_before: float,
        actual_result: float,
        expected_result: float
    ):
        """记录Elo变化历史"""
        history = LeagueEloHistory(
            league_code=self.league_code,
            team_name=team.team_name,
            elo_before=round(elo_before, 1),
            elo_after=round(elo_after, 1),
            elo_change=round(elo_change, 1),
            match_id=match_id,
            match_date=match_date,
            is_home=1 if is_home else 0,
            opponent=opponent,
            opponent_elo_before=round(opponent_elo_before, 1),
            actual_result=actual_result,
            expected_result=round(expected_result, 4)
        )
        self.db.add(history)
    
    def get_team_elo(self, team_name: str) -> Optional[Dict]:
        """获取球队Elo信息"""
        team = self.db.query(LeagueElo).filter(
            LeagueElo.league_code == self.league_code,
            LeagueElo.team_name == team_name
        ).first()
        
        if team:
            return team.to_dict()
        return None
    
    def get_league_standings(self, limit: int = None) -> List[Dict]:
        """获取联赛Elo排行榜"""
        query = self.db.query(LeagueElo).filter(
            LeagueElo.league_code == self.league_code
        ).order_by(LeagueElo.elo_rating.desc())
        
        if limit:
            query = query.limit(limit)
        
        return [t.to_dict() for t in query.all()]
    
    def commit(self):
        """提交更改"""
        self.db.commit()
    
    def rollback(self):
        """回滚更改"""
        self.db.rollback()
