"""
独立Elo评分系统 - 实时更新器

比赛结果录入时自动更新Elo评分
"""
from typing import Dict, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.league_elo import LeagueElo, LeagueEloHistory, LeagueEloConfig
from app.services.independent_elo import IndependentEloCalculator


class EloUpdater:
    """
    实时Elo更新器
    
    功能：
    1. 比赛结果录入时自动更新Elo
    2. 支持Elo回滚
    3. 批量更新处理
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def update_from_match_result(
        self,
        league_code: str,
        home_team: str,
        away_team: str,
        home_score: int,
        away_score: int,
        match_id: str = None,
        match_date: datetime = None,
        league_name: str = None
    ) -> Dict:
        """
        从比赛结果更新Elo
        
        Args:
            league_code: 联赛代码
            home_team: 主队名称
            away_team: 客队名称
            home_score: 主队进球
            away_score: 客队进球
            match_id: 比赛ID（可选）
            match_date: 比赛日期（可选）
            league_name: 联赛名称（可选）
        
        Returns:
            更新结果
        """
        calculator = IndependentEloCalculator(self.db, league_code, league_name)
        
        # 更新Elo
        result = calculator.update_elo_from_result(
            home_team_name=home_team,
            away_team_name=away_team,
            home_score=home_score,
            away_score=away_score,
            match_id=match_id,
            match_date=match_date
        )
        
        # 提交更改
        self.db.commit()
        
        # 获取更新后的Elo
        home_elo = calculator.get_team_elo(home_team)
        away_elo = calculator.get_team_elo(away_team)
        
        return {
            "status": "success",
            "league_code": league_code,
            "home_team": home_team,
            "away_team": away_team,
            "score": f"{home_score}:{away_score}",
            "home_elo": home_elo,
            "away_elo": away_elo,
            "elo_changes": result
        }
    
    def rollback_match(self, match_id: str, league_code: str) -> Dict:
        """
        回滚指定比赛的Elo变更
        
        Args:
            match_id: 比赛ID
            league_code: 联赛代码
        
        Returns:
            回滚结果
        """
        # 获取该比赛的所有历史记录
        history_records = self.db.query(LeagueEloHistory).filter(
            LeagueEloHistory.match_id == match_id,
            LeagueEloHistory.league_code == league_code
        ).all()
        
        if not history_records:
            return {
                "status": "not_found",
                "message": f"未找到比赛 {match_id} 的Elo变更记录"
            }
        
        # 按球队分组获取最新记录
        team_records = {}
        for record in history_records:
            key = f"{record.team_name}_{'home' if record.is_home else 'away'}"
            if key not in team_records:
                team_records[key] = record
        
        # 回滚每支球队的Elo
        for key, record in team_records.items():
            team = self.db.query(LeagueElo).filter(
                LeagueElo.league_code == league_code,
                LeagueElo.team_name == record.team_name
            ).first()
            
            if team:
                # 恢复到变更前的Elo
                team.elo_rating = record.elo_before
                # 恢复统计（简化处理）
                team.match_count = max(0, team.match_count - 1)
        
        # 删除历史记录
        for record in history_records:
            self.db.delete(record)
        
        self.db.commit()
        
        return {
            "status": "success",
            "message": f"已回滚比赛 {match_id} 的Elo变更",
            "affected_teams": list(set([r.team_name for r in history_records]))
        }
    
    def get_league_standings(self, league_code: str, limit: int = None) -> list:
        """获取联赛Elo排行榜"""
        calculator = IndependentEloCalculator(self.db, league_code)
        return calculator.get_league_standings(limit)
    
    def get_team_info(self, league_code: str, team_name: str) -> Optional[Dict]:
        """获取球队Elo信息"""
        calculator = IndependentEloCalculator(self.db, league_code)
        return calculator.get_team_elo(team_name)
    
    def get_team_history(
        self,
        league_code: str,
        team_name: str,
        limit: int = 20
    ) -> list:
        """获取球队Elo变化历史"""
        records = self.db.query(LeagueEloHistory).filter(
            LeagueEloHistory.league_code == league_code,
            LeagueEloHistory.team_name == team_name
        ).order_by(
            LeagueEloHistory.match_date.desc()
        ).limit(limit).all()
        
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
                "expected_result": r.expected_result
            }
            for r in records
        ]


class MatchResultHandler:
    """
    比赛结果处理器
    
    监听比赛结果录入，自动触发Elo更新
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.updater = EloUpdater(db)
    
    def handle_match_completed(
        self,
        match_id: str,
        league_code: str,
        home_team: str,
        away_team: str,
        home_score: int,
        away_score: int,
        match_date: datetime = None,
        league_name: str = None
    ) -> Dict:
        """
        处理比赛完成事件
        
        当比赛结果录入时调用此方法：
        1. 更新双方Elo
        2. 记录变更历史
        3. 通知相关模块
        """
        result = self.updater.update_from_match_result(
            league_code=league_code,
            home_team=home_team,
            away_team=away_team,
            home_score=home_score,
            away_score=away_score,
            match_id=match_id,
            match_date=match_date,
            league_name=league_name
        )
        
        # 可以在这里添加通知逻辑，如：
        # - 更新预测模型
        # - 发送通知
        # - 记录日志
        
        return result
    
    def bulk_update_from_results(self, results: list) -> Dict:
        """
        批量处理比赛结果
        
        Args:
            results: [
                {
                    "match_id": "xxx",
                    "league_code": "EPL",
                    "home_team": "Team A",
                    "away_team": "Team B",
                    "home_score": 2,
                    "away_score": 1,
                    "match_date": "2024-01-01"
                },
                ...
            ]
        
        Returns:
            批量处理结果
        """
        success_count = 0
        failed_count = 0
        errors = []
        
        for result in results:
            try:
                self.handle_match_completed(
                    match_id=result.get("match_id"),
                    league_code=result["league_code"],
                    home_team=result["home_team"],
                    away_team=result["away_team"],
                    home_score=result["home_score"],
                    away_score=result["away_score"],
                    match_date=result.get("match_date"),
                    league_name=result.get("league_name")
                )
                success_count += 1
            except Exception as e:
                failed_count += 1
                errors.append({
                    "match_id": result.get("match_id"),
                    "error": str(e)
                })
        
        return {
            "total": len(results),
            "success": success_count,
            "failed": failed_count,
            "errors": errors
        }
