# -*- coding: utf-8 -*-
"""
赛季过渡服务
============
处理联赛赛季间的Elo转换、回归、升降级等逻辑
"""

from datetime import datetime
from typing import Dict, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.models.team_elo_v2 import TeamEloCurrent, TeamEloRound, TeamEloSeasonTransition
from app.services.enhanced_elo import EnhancedEloCalculator, EloConfig


class SeasonTransitionService:
    """赛季过渡服务"""
    
    def __init__(self, elo_calculator: EnhancedEloCalculator = None):
        self.elo_calc = elo_calculator or EnhancedEloCalculator()
    
    def get_last_season_elo(self, db: Session, league_code: str) -> Dict[str, float]:
        """
        获取上赛季末各队Elo
        
        返回:
            {team_name: elo}
        """
        # 从team_elo_round获取上赛季最后轮的Elo
        result = db.execute(text("""
            SELECT team_name, elo
            FROM team_elo_round
            WHERE league_code = :league
            AND round_number = (
                SELECT MAX(round_number) 
                FROM team_elo_round 
                WHERE league_code = :league
                AND season = (
                    SELECT MAX(season) 
                    FROM team_elo_round 
                    WHERE league_code = :league
                )
            )
        """), {"league": league_code}).fetchall()
        
        return {row[0]: row[1] for row in result}
    
    def get_season_standings(self, db: Session, league_code: str, season: str) -> Dict[str, int]:
        """
        获取赛季末排名
        
        返回:
            {team_name: position}
        """
        from app.models.league_data_models import TeamSeasonStats
        
        # 获取最后一轮的排名
        last_round = db.execute(text("""
            SELECT MAX(round_number)
            FROM team_season_stats
            WHERE league_code = :league AND season = :season
        """), {"league": league_code, "season": season}).scalar()
        
        if not last_round:
            return {}
        
        standings = db.query(TeamSeasonStats).filter(
            TeamSeasonStats.league_code == league_code,
            TeamSeasonStats.season == season,
            TeamSeasonStats.round_number == last_round
        ).order_by(TeamSeasonStats.position).all()
        
        return {s.team_name: s.position for s in standings}
    
    def get_league_avg_elo(self, db: Session, league_code: str, season: str = None) -> float:
        """
        获取联赛平均Elo
        
        参数:
            db: 数据库会话
            league_code: 联赛代码
            season: 赛季（可选，不指定则取最后赛季）
        """
        if season:
            result = db.execute(text("""
                SELECT AVG(elo)
                FROM team_elo_round
                WHERE league_code = :league
                AND season = :season
                AND round_number = (
                    SELECT MAX(round_number) 
                    FROM team_elo_round 
                    WHERE league_code = :league
                    AND season = :season
                )
            """), {"league": league_code, "season": season}).scalar()
        else:
            result = db.execute(text("""
                SELECT AVG(elo)
                FROM team_elo_round
                WHERE league_code = :league
                AND round_number = (
                    SELECT MAX(round_number) 
                    FROM team_elo_round 
                    WHERE league_code = :league
                    AND season = (
                        SELECT MAX(season) 
                        FROM team_elo_round 
                        WHERE league_code = :league
                    )
                )
            """), {"league": league_code}).scalar()
        
        return result or self.elo_calc.config.INITIAL_ELO
    
    def get_season_teams(self, db: Session, league_code: str, season: str) -> set:
        """
        获取某赛季的所有球队
        """
        from app.models.league_data_models import LeagueMatch
        
        teams = db.query(LeagueMatch.home_team).filter(
            LeagueMatch.league_code == league_code,
            LeagueMatch.season == season
        ).distinct().all()
        
        return {t[0] for t in teams}
    
    def process_season_transition(
        self,
        db: Session,
        league_code: str,
        from_season: str,
        to_season: str,
        use_regression: bool = True,
        use_ranking: bool = False
    ) -> Dict[str, Dict[str, float]]:
        """
        处理赛季过渡
        
        参数:
            db: 数据库会话
            league_code: 联赛代码
            from_season: 起始赛季
            to_season: 目标赛季
            use_regression: 是否使用回归
            use_ranking: 是否使用排名调整
        
        返回:
            {
                'continued': {team: new_elo},  # 继续参赛的球队
                'promoted': {team: new_elo},   # 升级球队
                'demoted': {team: new_elo},     # 降级球队
                'new': {team: new_elo}           # 新加入球队
            }
        """
        # 获取上赛季Elo和排名
        last_season_elo = self.get_last_season_elo(db, league_code)
        last_season_standings = self.get_season_standings(db, league_code, from_season)
        
        # 获取两个赛季的球队列表
        from_teams = self.get_season_teams(db, league_code, from_season)
        to_teams = self.get_season_teams(db, league_code, to_season)
        
        # 分类球队
        continued_teams = from_teams & to_teams  # 继续参赛
        demoted_teams = from_teams - to_teams   # 降级/离开
        promoted_teams = to_teams - from_teams   # 升级/新加入
        new_teams = promoted_teams  # 新加入球队取升级球队的平均Elo
        
        # 计算新赛季初始Elo
        result = {
            'continued': {},
            'demoted': {},
            'promoted': {},
            'new': {}
        }
        
        # 处理继续参赛的球队
        total_teams = len(from_teams) if from_teams else 20
        for team in continued_teams:
            old_elo = last_season_elo.get(team, self.elo_calc.config.INITIAL_ELO)
            position = last_season_standings.get(team)
            
            new_elo = self.elo_calc.calculate_season_initial_elo(
                old_elo,
                position=position,
                total_teams=total_teams,
                use_regression=use_regression,
                use_ranking=use_ranking
            )
            
            result['continued'][team] = new_elo
            
            # 记录过渡
            self._record_transition(
                db, league_code, from_season, to_season, team,
                old_elo, new_elo, 'continued'
            )
        
        # 处理降级球队（保留Elo但记录）
        for team in demoted_teams:
            old_elo = last_season_elo.get(team, self.elo_calc.config.INITIAL_ELO)
            # 降级球队Elo下降
            new_elo = old_elo * 0.95
            
            result['demoted'][team] = new_elo
            
            self._record_transition(
                db, league_code, from_season, to_season, team,
                old_elo, new_elo, 'demoted'
            )
        
        # 处理升级/新加入球队（直接使用初始Elo，然后应用回归）
        for team in promoted_teams:
            # 升级球队使用1500初始值，然后应用50%回归
            new_elo = self.elo_calc.apply_season_regression(
                self.elo_calc.config.INITIAL_ELO,
                regression_factor=0.5  # 50%回归
            )
            
            result['promoted'][team] = new_elo
            
            self._record_transition(
                db, league_code, from_season, to_season, team,
                self.elo_calc.config.INITIAL_ELO, new_elo, 'promoted'
            )
        
        # 新球队使用初始值，应用80%回归到1500
        for team in new_teams:
            new_elo = self.elo_calc.apply_season_regression(
                self.elo_calc.config.INITIAL_ELO,
                regression_factor=0.8  # 80%回归
            )
            
            result['new'][team] = new_elo
            
            self._record_transition(
                db, league_code, from_season, to_season, team,
                self.elo_calc.config.INITIAL_ELO, new_elo, 'new_team'
            )
        
        db.commit()
        
        return result
    
    def _record_transition(
        self,
        db: Session,
        league_code: str,
        from_season: str,
        to_season: str,
        team_name: str,
        old_elo: float,
        new_elo: float,
        reason: str
    ):
        """记录Elo过渡"""
        transition = TeamEloSeasonTransition(
            league_code=league_code,
            from_season=from_season,
            to_season=to_season,
            team_name=team_name,
            old_elo=old_elo,
            new_elo=new_elo,
            adjustment_reason=reason,
            created_at=datetime.now()
        )
        db.add(transition)
    
    def apply_initial_elo(
        self,
        db: Session,
        league_code: str,
        team_elo_map: Dict[str, float]
    ):
        """
        应用初始Elo到数据库
        """
        for team_name, elo in team_elo_map.items():
            # 更新team_elo_current
            existing = db.query(TeamEloCurrent).filter(
                TeamEloCurrent.league_code == league_code,
                TeamEloCurrent.team_name == team_name
            ).first()
            
            if existing:
                existing.elo_rating = elo
            else:
                current = TeamEloCurrent(
                    league_code=league_code,
                    team_name=team_name,
                    elo_rating=elo
                )
                db.add(current)
        
        db.commit()
    
    def recalculate_with_regression(
        self,
        db: Session,
        league_code: str,
        use_regression: bool = True,
        use_ranking: bool = False
    ) -> Dict[str, int]:
        """
        重新计算所有赛季的Elo（带赛季回归）
        
        返回:
            {'processed': 处理赛季数, 'teams': 处理球队数}
        """
        from app.models.league_data_models import LeagueMatch
        
        # 获取该联赛所有赛季
        seasons = db.query(LeagueMatch.season).filter(
            LeagueMatch.league_code == league_code
        ).distinct().order_by(LeagueMatch.season).all()
        seasons = [s[0] for s in seasons]
        
        # 清除现有Elo数据
        db.query(TeamEloRound).filter(
            TeamEloRound.league_code == league_code
        ).delete()
        db.query(TeamEloCurrent).filter(
            TeamEloCurrent.league_code == league_code
        ).delete()
        db.query(TeamEloSeasonTransition).filter(
            TeamEloSeasonTransition.league_code == league_code
        ).delete()
        db.commit()
        
        # 重新计算
        current_elo = {}  # {team_name: elo}
        stats = {'processed': 0, 'teams': 0}
        
        for i, season in enumerate(seasons):
            if i > 0:
                # 处理赛季过渡
                prev_season = seasons[i - 1]
                transition_result = self.process_season_transition(
                    db, league_code, prev_season, season,
                    use_regression=use_regression,
                    use_ranking=use_ranking
                )
                
                # 应用过渡后的Elo
                all_new_elo = {}
                all_new_elo.update(transition_result.get('continued', {}))
                all_new_elo.update(transition_result.get('promoted', {}))
                all_new_elo.update(transition_result.get('new', {}))
                
                for team, elo in all_new_elo.items():
                    current_elo[team] = elo
            
            # 获取该赛季比赛并计算Elo
            matches = db.query(LeagueMatch).filter(
                LeagueMatch.league_code == league_code,
                LeagueMatch.season == season,
                LeagueMatch.status == 'finished',
                LeagueMatch.home_score.isnot(None)
            ).order_by(LeagueMatch.round_number, LeagueMatch.match_date).all()
            
            if not matches:
                continue
            
            # 获取该赛季参赛的所有球队（用于控制快照写入）
            season_teams = set()
            for m in matches:
                season_teams.add(m.home_team)
                season_teams.add(m.away_team)
            
            # 按轮次处理
            round_matches = {}
            for m in matches:
                r = m.round_number or 1
                if r not in round_matches:
                    round_matches[r] = []
                round_matches[r].append(m)
            
            for round_num in sorted(round_matches.keys()):
                round_m = round_matches[round_num]
                
                for m in round_m:
                    home_elo = current_elo.get(m.home_team, self.elo_calc.config.INITIAL_ELO)
                    away_elo = current_elo.get(m.away_team, self.elo_calc.config.INITIAL_ELO)
                    
                    delta_home, delta_away = self.elo_calc.calculate_elo_change(
                        home_elo, away_elo, m.home_score, m.away_score
                    )
                    
                    current_elo[m.home_team] = self.elo_calc.update_elo(home_elo, delta_home)
                    current_elo[m.away_team] = self.elo_calc.update_elo(away_elo, delta_away)
                
                # 保存本轮Elo快照（只保存本赛季参赛球队）
                for team in season_teams:
                    if team in current_elo:
                        snap = TeamEloRound(
                            league_code=league_code,
                            season=season,
                            round_number=round_num,
                            team_name=team,
                            elo=current_elo[team]
                        )
                        db.add(snap)
                
                db.commit()
            
            stats['processed'] += 1
            stats['teams'] = len(current_elo)
        
        # 更新当前Elo
        for team, elo in current_elo.items():
            existing = db.query(TeamEloCurrent).filter(
                TeamEloCurrent.league_code == league_code,
                TeamEloCurrent.team_name == team
            ).first()
            
            if existing:
                existing.elo_rating = elo
            else:
                current = TeamEloCurrent(
                    league_code=league_code,
                    team_name=team,
                    elo_rating=elo
                )
                db.add(current)
        
        db.commit()
        
        return stats


# 全局实例
_transition_service: Optional[SeasonTransitionService] = None


def get_transition_service() -> SeasonTransitionService:
    """获取全局赛季过渡服务实例"""
    global _transition_service
    if _transition_service is None:
        _transition_service = SeasonTransitionService()
    return _transition_service
