"""
独立Elo评分系统 v2.0 - 核心服务

架构设计：
1. TeamEloCurrent - 球队当前Elo（实时更新）
2. TeamEloRound - 每轮比赛Elo快照
3. TeamEloLog - Elo变化历史
"""
from typing import Dict, List, Optional, Tuple
from datetime import datetime, date
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from app.models.team_elo_v2 import TeamEloCurrent, TeamEloRound, TeamEloLog, LeagueEloConfig


# 联赛代码映射
LEAGUE_CODE_MAP = {
    "K联赛": "K1", "K2联赛": "K2",
    "英超": "EPL", "西甲": "LALIGA", "意甲": "SERIEA",
    "德甲": "BUNDESLIGA", "德乙": "BUNDESLIGA2",
    "法甲": "LIGUE1", "法乙": "LIGUE2",
    "荷甲": "EREDIVISIE", "荷乙": "EREDIVISIE2",
    "葡超": "PRIMERA", "瑞超历史数据": "SWE", "瑞超": "SWE",
    "挪超": "NOR", "芬超": "FIN", "苏超": "SCO",
    "英冠": "CHAMPIONSHIP", "英联杯": "EFL",
    "欧冠": "UCL", "欧联杯": "UEL",
    "巴西甲": "BRA", "巴西杯": "BRA_CUP",
    "日职": "J1", "日职乙": "J2",
}

# 主场优势参数
LEAGUE_HOME_ADVANTAGE = {
    "K1": 60, "K2": 55, "EPL": 65, "LALIGA": 70,
    "SERIEA": 68, "BUNDESLIGA": 72, "BUNDESLIGA2": 65,
    "LIGUE1": 70, "LIGUE2": 68, "EREDIVISIE": 65,
    "EREDIVISIE2": 60, "PRIMERA": 68, "SWE": 60,
    "NOR": 65, "FIN": 55, "SCO": 65, "CHAMPIONSHIP": 62,
    "EFL": 55, "UCL": 50, "UEL": 52, "BRA": 60,
    "BRA_CUP": 55, "J1": 55, "J2": 52,
}

# K值参数
LEAGUE_K_VALUE = {
    "K1": 32, "K2": 32, "EPL": 32, "LALIGA": 32,
    "SERIEA": 32, "BUNDESLIGA": 32, "BUNDESLIGA2": 30,
    "LIGUE1": 32, "LIGUE2": 30, "EREDIVISIE": 32,
    "EREDIVISIE2": 30, "PRIMERA": 32, "SWE": 32,
    "NOR": 32, "FIN": 32, "SCO": 32, "CHAMPIONSHIP": 32,
    "EFL": 30, "UCL": 28, "UEL": 28, "BRA": 32,
    "BRA_CUP": 30, "J1": 32, "J2": 30,
}


class TeamEloService:
    """
    球队Elo服务 - v2.0
    
    核心功能：
    1. 计算预期胜率
    2. 更新Elo评分
    3. 轮次快照管理
    4. 动态数据分析
    """
    
    DEFAULT_INITIAL_ELO = 1500.0
    DEFAULT_K_VALUE = 32.0
    DEFAULT_HOME_ADVANTAGE = 65.0
    
    def __init__(self, db: Session, league_code: str, league_name: str = None):
        self.db = db
        self.league_code = league_code
        self.league_name = league_name
        
        # 获取联赛配置
        config = self._get_or_create_config()
        self.initial_elo = config.initial_elo
        self.k_value = config.k_value
        self.home_advantage = config.home_advantage
        self.rating_floor = config.rating_floor
        self.rating_ceiling = config.rating_ceiling
    
    def _get_or_create_config(self) -> LeagueEloConfig:
        """获取或创建联赛配置"""
        config = self.db.query(LeagueEloConfig).filter(
            LeagueEloConfig.league_code == self.league_code
        ).first()
        
        if not config:
            config = LeagueEloConfig(
                league_code=self.league_code,
                league_name=self.league_name or self.league_code,
                initial_elo=self.DEFAULT_INITIAL_ELO,
                k_value=self.DEFAULT_K_VALUE,
                home_advantage=LEAGUE_HOME_ADVANTAGE.get(self.league_code, self.DEFAULT_HOME_ADVANTAGE),
                rating_floor=1000.0,
                rating_ceiling=2000.0,
                is_initialized=0,
            )
            self.db.add(config)
            self.db.flush()
        
        return config
    
    def get_or_create_team(self, team_name: str, is_home: bool = True) -> TeamEloCurrent:
        """获取或创建球队Elo记录"""
        team = self.db.query(TeamEloCurrent).filter(
            and_(
                TeamEloCurrent.league_code == self.league_code,
                TeamEloCurrent.team_name == team_name
            )
        ).first()
        
        if not team:
            team = TeamEloCurrent(
                team_name=team_name,
                league_code=self.league_code,
                league_name=self.league_name,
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
        计算预期胜率（基于Elo）
        
        Returns:
            (home_win_prob, draw_prob, away_win_prob)
        """
        # 主场优势
        adjusted_home_elo = home_elo + self.home_advantage
        
        # Elo差值
        elo_diff = adjusted_home_elo - away_elo
        
        # 计算胜率
        home_win_prob = 1.0 / (1.0 + 10.0 ** ((away_elo - adjusted_home_elo) / 400.0))
        
        # 平局概率
        total = home_win_prob + (1.0 - home_win_prob)
        draw_prob = 0.28 - 0.05 * abs(elo_diff) / 100
        draw_prob = max(0.20, min(0.35, draw_prob))
        
        # 归一化
        home_prob = home_win_prob * (1 - draw_prob)
        away_prob = (1 - home_win_prob) * (1 - draw_prob)
        
        return round(home_prob, 4), round(draw_prob, 4), round(away_prob, 4)
    
    def calculate_elo_prob(self, home_team_name: str, away_team_name: str) -> Dict[str, float]:
        """计算两队交手的Elo概率"""
        home_team = self.get_or_create_team(home_team_name)
        away_team = self.get_or_create_team(away_team_name)
        
        home_prob, draw_prob, away_prob = self.calculate_expected_score(
            home_team.elo_rating, away_team.elo_rating
        )
        
        return {"home": home_prob, "draw": draw_prob, "away": away_prob}
    
    def update_elo_from_result(
        self,
        home_team_name: str,
        away_team_name: str,
        home_score: int,
        away_score: int,
        match_id: str = None,
        match_date: datetime = None,
        round_number: int = None,
    ) -> Dict:
        """
        根据比赛结果更新Elo评分
        """
        home_team = self.get_or_create_team(home_team_name, is_home=True)
        away_team = self.get_or_create_team(away_team_name, is_home=False)
        
        # 计算实际结果
        if home_score > away_score:
            home_result, away_result = 1.0, 0.0
            home_result_str, away_result_str = "win", "loss"
        elif home_score < away_score:
            home_result, away_result = 0.0, 1.0
            home_result_str, away_result_str = "loss", "win"
        else:
            home_result, away_result = 0.5, 0.5
            home_result_str, away_result_str = "draw", "draw"
        
        # 计算预期结果
        home_prob, draw_prob, away_prob = self.calculate_expected_score(
            home_team.elo_rating, away_team.elo_rating
        )
        
        # Elo变化
        home_elo_change = self.k_value * (home_result - home_prob)
        away_elo_change = self.k_value * (away_result - (1 - home_prob - draw_prob))
        
        # 记录变化前
        home_elo_before = home_team.elo_rating
        away_elo_before = away_team.elo_rating
        
        # 更新Elo
        new_home_elo = max(self.rating_floor, min(self.rating_ceiling, home_team.elo_rating + home_elo_change))
        new_away_elo = max(self.rating_floor, min(self.rating_ceiling, away_team.elo_rating + away_elo_change))
        
        home_team.elo_rating = new_home_elo
        away_team.elo_rating = new_away_elo
        
        # 更新统计
        home_team.match_count += 1
        away_team.match_count += 1
        home_team.home_match_count += 1
        
        home_team.goals_scored += home_score
        home_team.goals_conceded += away_score
        away_team.goals_scored += away_score
        away_team.goals_conceded += home_score
        
        # 更新胜负平
        if home_result == 1:
            home_team.win_count += 1
            away_team.loss_count += 1
            home_team.home_win_count += 1
        elif home_result == 0.5:
            home_team.draw_count += 1
            away_team.draw_count += 1
        else:
            home_team.loss_count += 1
            away_team.win_count += 1
        
        # 更新时间
        parsed_date = self._parse_date(match_date)
        home_team.elo_updated_at = parsed_date
        away_team.elo_updated_at = parsed_date
        
        # 记录历史
        self._record_history(
            team=home_team,
            elo_before=home_elo_before,
            elo_after=new_home_elo,
            elo_change=home_elo_change,
            match_id=match_id,
            match_date=parsed_date,
            round_number=round_number,
            is_home=True,
            opponent=away_team_name,
            opponent_elo_before=away_elo_before,
            actual_result=home_result,
            expected_result=home_prob,
            home_score=home_score,
            away_score=away_score,
        )
        
        self._record_history(
            team=away_team,
            elo_before=away_elo_before,
            elo_after=new_away_elo,
            elo_change=away_elo_change,
            match_id=match_id,
            match_date=parsed_date,
            round_number=round_number,
            is_home=False,
            opponent=home_team_name,
            opponent_elo_before=home_elo_before,
            actual_result=away_result,
            expected_result=1 - home_prob - draw_prob,
            home_score=home_score,
            away_score=away_score,
        )
        
        return {
            "home": {"elo_before": round(home_elo_before, 1), "elo_after": round(new_home_elo, 1), "change": round(home_elo_change, 1)},
            "away": {"elo_before": round(away_elo_before, 1), "elo_after": round(new_away_elo, 1), "change": round(away_elo_change, 1)},
        }
    
    def _record_history(self, **kwargs):
        """记录Elo变化历史"""
        history = TeamEloLog(
            league_code=self.league_code,
            team_name=kwargs['team'].team_name,
            elo_before=round(kwargs['elo_before'], 1),
            elo_after=round(kwargs['elo_after'], 1),
            elo_change=round(kwargs['elo_change'], 1),
            match_id=kwargs.get('match_id'),
            match_date=kwargs.get('match_date'),
            round_number=kwargs.get('round_number'),
            is_home=1 if kwargs.get('is_home') else 0,
            opponent=kwargs.get('opponent'),
            opponent_elo_before=round(kwargs.get('opponent_elo_before', 0), 1),
            actual_result=kwargs.get('actual_result'),
            expected_result=round(kwargs.get('expected_result', 0), 4),
            home_score=kwargs.get('home_score'),
            away_score=kwargs.get('away_score'),
        )
        self.db.add(history)
    
    def _parse_date(self, date_val) -> datetime:
        """解析日期"""
        if not date_val:
            return datetime.now()
        if isinstance(date_val, datetime):
            return date_val
        if isinstance(date_val, date):
            return datetime.combine(date_val, datetime.min.time())
        if isinstance(date_val, str):
            for fmt in ['%Y-%m-%d', '%Y/%m/%d', '%Y%m%d']:
                try:
                    return datetime.strptime(date_val, fmt)
                except ValueError:
                    continue
        return datetime.now()
    
    def get_team_elo(self, team_name: str) -> Optional[Dict]:
        """获取球队Elo信息"""
        team = self.db.query(TeamEloCurrent).filter(
            and_(
                TeamEloCurrent.league_code == self.league_code,
                TeamEloCurrent.team_name == team_name
            )
        ).first()
        
        if team:
            return team.to_dict()
        return None
    
    def get_standings(self, limit: int = None) -> List[Dict]:
        """获取联赛Elo排行榜"""
        query = self.db.query(TeamEloCurrent).filter(
            TeamEloCurrent.league_code == self.league_code
        ).order_by(TeamEloCurrent.elo_rating.desc())
        
        if limit:
            query = query.limit(limit)
        
        return [t.to_dict() for t in query.all()]
    
    def get_team_history(self, team_name: str, limit: int = 20) -> List[Dict]:
        """获取球队Elo变化历史"""
        records = self.db.query(TeamEloLog).filter(
            and_(
                TeamEloLog.league_code == self.league_code,
                TeamEloLog.team_name == team_name
            )
        ).order_by(TeamEloLog.match_date.desc()).limit(limit).all()
        
        return [
            {
                "match_date": r.match_date.isoformat() if r.match_date else None,
                "match_id": r.match_id,
                "opponent": r.opponent,
                "is_home": bool(r.is_home),
                "elo_before": r.elo_before,
                "elo_after": r.elo_after,
                "elo_change": r.elo_change,
                "actual_result": r.actual_result,
                "expected_result": r.expected_result,
                "score": f"{r.home_score}:{r.away_score}" if r.home_score is not None else None,
            }
            for r in records
        ]
    
    def get_dynamic_stats(self, team_name: str, recent_rounds: int = 5) -> Dict:
        """获取球队动态数据（近N轮表现）"""
        # 获取最近N轮的战绩
        records = self.db.query(TeamEloLog).filter(
            and_(
                TeamEloLog.league_code == self.league_code,
                TeamEloLog.team_name == team_name
            )
        ).order_by(TeamEloLog.match_date.desc()).limit(recent_rounds * 2).all()
        
        # 统计
        wins, draws, losses = 0, 0, 0
        goals_scored, goals_conceded = 0, 0
        elo_changes = []
        
        for r in records[:recent_rounds]:
            if r.actual_result == 1:
                wins += 1
            elif r.actual_result == 0.5:
                draws += 1
            else:
                losses += 1
            
            if r.home_score is not None and r.away_score is not None:
                if r.is_home:
                    goals_scored += r.home_score
                    goals_conceded += r.away_score
                else:
                    goals_scored += r.away_score
                    goals_conceded += r.home_score
            
            elo_changes.append(r.elo_change)
        
        avg_elo_change = sum(elo_changes) / len(elo_changes) if elo_changes else 0
        
        return {
            "recent_rounds": recent_rounds,
            "wins": wins,
            "draws": draws,
            "losses": losses,
            "goals_scored": goals_scored,
            "goals_conceded": goals_conceded,
            "goal_diff": goals_scored - goals_conceded,
            "avg_elo_change": round(avg_elo_change, 1),
            "form_score": wins * 3 + draws * 1,  # 近期状态评分
        }
    
    def commit(self):
        """提交更改"""
        self.db.commit()
    
    def rollback(self):
        """回滚更改"""
        self.db.rollback()
