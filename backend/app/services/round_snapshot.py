"""
独立Elo评分系统 v2.0 - 轮次快照管理器

功能：
1. 赛季开始时初始化轮次快照
2. 每轮比赛结束后保存Elo快照
3. 支持跨轮次Elo变化分析
"""
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, func

from app.models.team_elo_v2 import TeamEloCurrent, TeamEloRound, TeamEloLog, LeagueEloConfig


class RoundSnapshotManager:
    """
    轮次快照管理器
    
    管理每轮比赛的Elo快照，用于分析Elo动态变化趋势
    """
    
    def __init__(self, db: Session, league_code: str):
        self.db = db
        self.league_code = league_code
    
    def get_or_create_round(self, round_number: int, match_date: datetime = None) -> int:
        """
        获取或创建轮次记录
        
        Returns:
            round_number (确保一致)
        """
        # 检查轮次是否已存在
        existing = self.db.query(TeamEloRound).filter(
            and_(
                TeamEloRound.league_code == self.league_code,
                TeamEloRound.round_number == round_number
            )
        ).first()
        
        if not existing:
            # 获取当前最大轮次
            max_round = self.db.query(func.max(TeamEloRound.round_number)).filter(
                TeamEloRound.league_code == self.league_code
            ).scalar() or 0
            
            if round_number <= max_round:
                return round_number
        
        return round_number
    
    def save_round_snapshot(
        self,
        round_number: int,
        match_date: datetime = None,
        round_name: str = None,
    ) -> Dict:
        """
        保存当前Elo快照到指定轮次
        
        在每轮比赛结束后调用，保存所有球队的Elo状态
        """
        teams = self.db.query(TeamEloCurrent).filter(
            TeamEloCurrent.league_code == self.league_code
        ).all()
        
        saved_count = 0
        for team in teams:
            # 检查是否已有该轮快照
            existing = self.db.query(TeamEloRound).filter(
                and_(
                    TeamEloRound.league_code == self.league_code,
                    TeamEloRound.team_name == team.team_name,
                    TeamEloRound.round_number == round_number
                )
            ).first()
            
            if existing:
                # 更新快照
                existing.elo_after = team.elo_rating
                existing.elo_change = round(team.elo_rating - existing.elo_before, 1) if existing.elo_before else 0
                existing.match_date = match_date
            else:
                # 创建新快照
                snapshot = TeamEloRound(
                    team_name=team.team_name,
                    league_code=self.league_code,
                    round_number=round_number,
                    round_name=round_name or f"第{round_number}轮",
                    match_date=match_date,
                    elo_before=team.elo_rating,  # 该轮开始前
                    elo_after=team.elo_rating,    # 该轮结束后（还没比赛，所以相同）
                    elo_change=0,
                    cumulative_match_count=team.match_count,
                    cumulative_win=team.win_count,
                    cumulative_draw=team.draw_count,
                    cumulative_loss=team.loss_count,
                )
                self.db.add(snapshot)
            
            saved_count += 1
        
        self.db.commit()
        
        return {
            "status": "success",
            "round_number": round_number,
            "saved_count": saved_count,
        }
    
    def update_round_with_results(
        self,
        round_number: int,
        team_name: str,
        match_result: str,
        goals_scored: int,
        goals_conceded: int,
    ):
        """更新轮次快照中的比赛结果"""
        snapshot = self.db.query(TeamEloRound).filter(
            and_(
                TeamEloRound.league_code == self.league_code,
                TeamEloRound.team_name == team_name,
                TeamEloRound.round_number == round_number
            )
        ).first()
        
        if snapshot:
            snapshot.match_result = match_result
            snapshot.goals_scored = goals_scored
            snapshot.goals_conceded = goals_conceded
            snapshot.matches_played = 1
    
    def get_round_snapshot(self, round_number: int) -> List[Dict]:
        """获取指定轮次的Elo快照"""
        snapshots = self.db.query(TeamEloRound).filter(
            and_(
                TeamEloRound.league_code == self.league_code,
                TeamEloRound.round_number == round_number
            )
        ).order_by(TeamEloRound.elo_after.desc()).all()
        
        return [
            {
                "team_name": s.team_name,
                "round_number": s.round_number,
                "round_name": s.round_name,
                "elo_before": s.elo_before,
                "elo_after": s.elo_after,
                "elo_change": s.elo_change,
                "match_result": s.match_result,
                "goals_scored": s.goals_scored,
                "goals_conceded": s.goals_conceded,
                "cumulative_match_count": s.cumulative_match_count,
            }
            for s in snapshots
        ]
    
    def get_elo_trend(self, team_name: str, from_round: int = None, to_round: int = None) -> List[Dict]:
        """获取球队Elo变化趋势"""
        query = self.db.query(TeamEloRound).filter(
            and_(
                TeamEloRound.league_code == self.league_code,
                TeamEloRound.team_name == team_name
            )
        )
        
        if from_round:
            query = query.filter(TeamEloRound.round_number >= from_round)
        if to_round:
            query = query.filter(TeamEloRound.round_number <= to_round)
        
        snapshots = query.order_by(TeamEloRound.round_number).all()
        
        return [
            {
                "round_number": s.round_number,
                "round_name": s.round_name,
                "elo_after": s.elo_after,
                "elo_change": s.elo_change,
                "match_result": s.match_result,
                "goals_scored": s.goals_scored,
                "goals_conceded": s.goals_conceded,
            }
            for s in snapshots
        ]
    
    def get_round_comparison(self, round_a: int, round_b: int) -> List[Dict]:
        """对比两个轮次的Elo变化"""
        snapshots_a = {s.team_name: s for s in self.db.query(TeamEloRound).filter(
            and_(
                TeamEloRound.league_code == self.league_code,
                TeamEloRound.round_number == round_a
            )
        ).all()}
        
        snapshots_b = {s.team_name: s for s in self.db.query(TeamEloRound).filter(
            and_(
                TeamEloRound.league_code == self.league_code,
                TeamEloRound.round_number == round_b
            )
        ).all()}
        
        all_teams = set(snapshots_a.keys()) | set(snapshots_b.keys())
        
        comparison = []
        for team_name in all_teams:
            elo_a = snapshots_a.get(team_name)
            elo_b = snapshots_b.get(team_name)
            
            comparison.append({
                "team_name": team_name,
                "elo_round_a": elo_a.elo_after if elo_a else None,
                "elo_round_b": elo_b.elo_after if elo_b else None,
                "elo_change": (elo_b.elo_after - elo_a.elo_after) if (elo_a and elo_b) else None,
            })
        
        # 按变化量排序
        comparison.sort(key=lambda x: x.get('elo_change') or 0, reverse=True)
        
        return comparison


class RoundProcessor:
    """
    轮次处理器
    
    处理每轮比赛的Elo更新和快照保存
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def process_match(
        self,
        league_code: str,
        home_team: str,
        away_team: str,
        home_score: int,
        away_score: int,
        match_date: datetime = None,
        round_number: int = None,
        match_id: str = None,
    ) -> Dict:
        """处理单场比赛"""
        from app.services.team_elo_service import TeamEloService
        
        service = TeamEloService(self.db, league_code)
        
        # 更新Elo
        result = service.update_elo_from_result(
            home_team_name=home_team,
            away_team_name=away_team,
            home_score=home_score,
            away_score=away_score,
            match_id=match_id,
            match_date=match_date,
            round_number=round_number,
        )
        
        # 确定结果字符串
        if home_score > away_score:
            home_result, away_result = "win", "loss"
        elif home_score < away_score:
            home_result, away_result = "loss", "win"
        else:
            home_result, away_result = "draw", "draw"
        
        # 更新轮次快照
        if round_number:
            snapshot_manager = RoundSnapshotManager(self.db, league_code)
            snapshot_manager.update_round_with_results(
                round_number=round_number,
                team_name=home_team,
                match_result=home_result,
                goals_scored=home_score,
                goals_conceded=away_score,
            )
            snapshot_manager.update_round_with_results(
                round_number=round_number,
                team_name=away_team,
                match_result=away_result,
                goals_scored=away_score,
                goals_conceded=home_score,
            )
        
        self.db.commit()
        
        return result
    
    def finalize_round(self, league_code: str, round_number: int, match_date: datetime = None) -> Dict:
        """完成一轮比赛，保存快照"""
        from app.services.team_elo_service import TeamEloService
        
        # 更新联赛配置中的当前轮次
        config = self.db.query(LeagueEloConfig).filter(
            LeagueEloConfig.league_code == league_code
        ).first()
        
        if config:
            config.current_round = round_number
            config.last_updated = datetime.now()
        
        # 保存轮次快照
        snapshot_manager = RoundSnapshotManager(self.db, league_code)
        result = snapshot_manager.save_round_snapshot(
            round_number=round_number,
            match_date=match_date,
            round_name=f"第{round_number}轮",
        )
        
        self.db.commit()
        
        return result
    
    def start_new_round(self, league_code: str, round_number: int) -> Dict:
        """开始新轮次（创建初始快照）"""
        snapshot_manager = RoundSnapshotManager(self.db, league_code)
        result = snapshot_manager.save_round_snapshot(
            round_number=round_number,
            match_date=datetime.now(),
            round_name=f"第{round_number}轮",
        )
        
        return result
