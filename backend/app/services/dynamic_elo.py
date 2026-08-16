"""
动态ELO计算服务 v3
基于比赛结果自动更新球队ELO评分

策略：
- 联赛比赛 → 使用标准ELO公式更新（联赛样本多，足够准确）
- 杯赛比赛 → 基础ELO微调（±5分，杯赛样本少不宜大调）

ELO计算公式:
预期胜率 = 1 / (1 + 10^((对手ELO - 我的ELO) / 400))
新ELO = 旧ELO + K × (实际结果 - 预期胜率)
"""
import logging
from datetime import datetime
from typing import Optional, Dict, List
from sqlalchemy.orm import Session

from app.models.team import Team, TeamEloHistory

logger = logging.getLogger(__name__)

# 联赛K值配置（数值越大，调整越快）
LEAGUE_K_VALUES = {
    'k_league': 24,      # K联赛
    'eliteserien': 26,   # 挪超
    'allsvenskan': 26,   # 瑞典超
    'veikkausliiga': 22, # 芬超
    'mls': 24,           # 美职联
    'premier_league': 20,  # 英超
    'la_liga': 20,        # 西甲
    'bundesliga': 20,     # 德甲
    'serie_a': 20,        # 意甲
    'ligue_1': 20,        # 法甲
    'default': 24,
}

# 主场ELO加成（主场优势）
HOME_ADVANTAGE = 65

# 杯赛微调参数
CUP_WIN_ADJUSTMENT = 5      # 杯赛获胜加成
CUP_DRAW_ADJUSTMENT = 0    # 杯赛平局不加不减
CUP_LOSS_ADJUSTMENT = -5   # 杯赛失败减分

# 赛事类型分类
LEAGUE_KEYWORDS = ['联赛', 'K联赛', '挪超', '瑞典超', '芬超', '英超', '西甲', '德甲', '意甲', '法甲', '美职联', '中超', 'J联赛']
CUP_KEYWORDS = ['杯', '冠军杯', '欧冠', '欧罗巴', '欧协联', '亚洲杯', '亚冠', '足总杯', '国王杯', '意大利杯', '德国杯', '法国杯', '联赛杯']


def classify_competition(competition_name: str) -> str:
    """根据赛事名称判断赛事类型

    Returns:
        'league' - 联赛
        'cup' - 杯赛
    """
    if not competition_name:
        return 'league'

    name = competition_name.lower()

    # 检查是否是杯赛
    for cup_keyword in CUP_KEYWORDS:
        if cup_keyword.lower() in name:
            return 'cup'

    # 检查是否是联赛
    for league_keyword in LEAGUE_KEYWORDS:
        if league_keyword.lower() in name:
            return 'league'

    # 默认按联赛处理（大多数比赛是联赛）
    return 'league'


class DynamicEloCalculator:
    """动态ELO计算器 v3 - 联赛为主，杯赛微调"""

    def __init__(self, db: Session):
        self.db = db

    def _get_k_value(self, league: str) -> int:
        """获取联赛对应的K值"""
        league_lower = league.lower().replace(' ', '_').replace('-', '_')
        for key, value in LEAGUE_K_VALUES.items():
            if key in league_lower:
                return value
        return LEAGUE_K_VALUES['default']

    def _calculate_expected_score(self, team_elo: float, opponent_elo: float, is_home: bool) -> float:
        """计算预期得分（胜率）"""
        if is_home:
            team_elo += HOME_ADVANTAGE
        else:
            opponent_elo += HOME_ADVANTAGE

        elo_diff = opponent_elo - team_elo
        expected = 1 / (1 + 10 ** (elo_diff / 400))
        return expected

    def _get_match_result(self, home_score: int, away_score: int, is_home: bool) -> float:
        """获取比赛结果"""
        if home_score > away_score:
            return 1.0 if is_home else 0.0
        elif home_score < away_score:
            return 0.0 if is_home else 1.0
        else:
            return 0.5

    def update_elo_from_result(
        self,
        home_team_name: str,
        away_team_name: str,
        home_score: int,
        away_score: int,
        league: str,
        season: str,
        match_date: Optional[datetime] = None,
        match_id: Optional[int] = None
    ) -> Dict:
        """根据比赛结果更新两队ELO

        策略：
        - 联赛比赛：使用标准ELO公式更新
        - 杯赛比赛：基础ELO微调（±5分）

        Args:
            home_team_name: 主队名称
            away_team_name: 客队名称
            home_score: 主队进球
            away_score: 客队进球
            league: 赛事名称
            season: 赛季
            match_date: 比赛日期
            match_id: 比赛ID

        Returns:
            更新结果信息
        """
        if match_date is None:
            match_date = datetime.now()

        comp_type = classify_competition(league)

        # 查找或创建球队记录
        home_team = self._get_or_create_team(home_team_name, league)
        away_team = self._get_or_create_team(away_team_name, league)

        if not home_team or not away_team:
            return {
                'success': False,
                'error': '球队未找到且无法创建',
                'home_team': home_team_name,
                'away_team': away_team_name
            }

        # 记录更新前的ELO
        old_home_elo = home_team.elo_rating or 1500
        old_away_elo = away_team.elo_rating or 1500

        if comp_type == 'league':
            # 联赛比赛：使用标准ELO公式
            new_home_elo, new_away_elo = self._calculate_league_elo(
                old_home_elo, old_away_elo, home_score, away_score, league
            )
        else:
            # 杯赛比赛：微调ELO
            new_home_elo, new_away_elo = self._calculate_cup_elo(
                old_home_elo, old_away_elo, home_score, away_score
            )

        # 更新球队ELO
        home_team.elo_rating = round(new_home_elo, 1)
        away_team.elo_rating = round(new_away_elo, 1)
        home_team.elo_season = season
        away_team.elo_season = season
        home_team.elo_updated_at = match_date
        away_team.elo_updated_at = match_date
        home_team.elo_source = f'dynamic_{comp_type}'
        away_team.elo_source = f'dynamic_{comp_type}'

        # 记录ELO历史
        self._record_elo_history(home_team.id, home_team.elo_rating, season, league, match_date, match_id, comp_type)
        self._record_elo_history(away_team.id, away_team.elo_rating, season, league, match_date, match_id, comp_type)

        self.db.commit()

        logger.info(
            f"ELO更新 [{comp_type}] {home_team_name}({old_home_elo:.0f}->{home_team.elo_rating:.0f}) "
            f"vs {away_team_name}({old_away_elo:.0f}->{away_team.elo_rating:.0f}), "
            f"比分: {home_score}-{away_score}"
        )

        return {
            'success': True,
            'competition_type': comp_type,
            'home_team': {
                'name': home_team_name,
                'old_elo': old_home_elo,
                'new_elo': home_team.elo_rating,
                'change': round(home_team.elo_rating - old_home_elo, 1)
            },
            'away_team': {
                'name': away_team_name,
                'old_elo': old_away_elo,
                'new_elo': away_team.elo_rating,
                'change': round(away_team.elo_rating - old_away_elo, 1)
            },
            'match_score': f"{home_score}-{away_score}"
        }

    def _calculate_league_elo(
        self,
        home_elo: float,
        away_elo: float,
        home_score: int,
        away_score: int,
        league: str
    ) -> tuple:
        """计算联赛比赛的ELO变化（使用标准公式）"""
        k_value = self._get_k_value(league)

        # 计算预期得分（考虑主场优势）
        # 主队获得主场加成
        home_with_advantage = home_elo + HOME_ADVANTAGE
        
        # 预期胜率
        home_expected = 1 / (1 + 10 ** ((away_elo - home_with_advantage) / 400))
        away_expected = 1 - home_expected

        # 获取实际比赛结果
        if home_score > away_score:
            home_actual, away_actual = 1.0, 0.0
        elif home_score < away_score:
            home_actual, away_actual = 0.0, 1.0
        else:
            home_actual, away_actual = 0.5, 0.5

        # 计算新的ELO
        new_home_elo = home_elo + k_value * (home_actual - home_expected)
        new_away_elo = away_elo + k_value * (away_actual - away_expected)

        return new_home_elo, new_away_elo

    def _calculate_cup_elo(
        self,
        home_elo: float,
        away_elo: float,
        home_score: int,
        away_score: int
    ) -> tuple:
        """计算杯赛比赛的ELO微调（±5分）"""
        # 主场视角判断胜负
        if home_score > away_score:
            # 主队获胜：主队+5，客队-5
            home_change = CUP_WIN_ADJUSTMENT
            away_change = CUP_LOSS_ADJUSTMENT
        elif home_score < away_score:
            # 主队失败：主队-5，客队+5
            home_change = CUP_LOSS_ADJUSTMENT
            away_change = CUP_WIN_ADJUSTMENT
        else:
            # 平局：双方不变
            home_change = CUP_DRAW_ADJUSTMENT
            away_change = CUP_DRAW_ADJUSTMENT

        return home_elo + home_change, away_elo + away_change

    def _get_or_create_team(self, team_name: str, league: str) -> Optional[Team]:
        """获取或创建球队记录"""
        team = self.db.query(Team).filter(Team.name == team_name).first()

        if not team:
            # 尝试模糊匹配
            team = self.db.query(Team).filter(Team.name.like(f"%{team_name[:4]}%")).first()

        if not team:
            # 创建新球队
            logger.warning(f"球队不存在，创建新记录: {team_name}")
            team = Team(
                name=team_name,
                league=league,
                elo_rating=1500.0,
                elo_season=datetime.now().year,
                elo_source='dynamic_created',
                home_advantage=HOME_ADVANTAGE / 65
            )
            self.db.add(team)
            self.db.flush()
            return team

        return team

    def _record_elo_history(
        self,
        team_id: int,
        elo_rating: float,
        season: str,
        league: str,
        match_date: datetime,
        match_id: Optional[int] = None,
        comp_type: str = 'league'
    ):
        """记录ELO历史变更"""
        last_record = self.db.query(TeamEloHistory).filter(
            TeamEloHistory.team_id == team_id,
            TeamEloHistory.season == season
        ).order_by(TeamEloHistory.collected_at.desc()).first()

        if last_record and abs(last_record.elo_rating - elo_rating) < 0.1:
            return

        history = TeamEloHistory(
            team_id=team_id,
            season=season,
            elo_rating=elo_rating,
            source=f'dynamic_{comp_type}',
            source_url=f"match_{match_id}" if match_id else None,
            collected_at=match_date
        )
        self.db.add(history)

    def batch_update_from_results(
        self,
        results: List[Dict],
        league: str,
        season: str
    ) -> Dict:
        """批量更新多场比赛的ELO"""
        updates = []
        errors = []

        for result in results:
            try:
                update = self.update_elo_from_result(
                    home_team_name=result['home_team'],
                    away_team_name=result['away_team'],
                    home_score=result['home_score'],
                    away_score=result['away_score'],
                    league=league,
                    season=season,
                    match_date=result.get('match_date'),
                    match_id=result.get('match_id')
                )
                if update['success']:
                    updates.append(update)
                else:
                    errors.append(update)
            except Exception as e:
                logger.error(f"更新ELO失败: {result}, 错误: {e}")
                errors.append({'result': result, 'error': str(e)})

        return {
            'total': len(results),
            'updated': len(updates),
            'error_count': len(errors),
            'updates': updates,
            'errors': errors
        }

    def get_team_elo(self, team_name: str) -> Optional[Dict]:
        """获取球队当前ELO"""
        team = self.db.query(Team).filter(Team.name == team_name).first()
        if not team:
            return None

        return {
            'name': team.name,
            'elo': team.elo_rating or 1500,
            'season': team.elo_season,
            'updated_at': team.elo_updated_at.isoformat() if team.elo_updated_at else None,
            'source': team.elo_source,
            'league': team.league
        }

    def get_league_rankings(self, league: str, limit: int = 20) -> List[Dict]:
        """获取联赛ELO排名"""
        teams = self.db.query(Team).filter(
            Team.league.like(f"%{league}%")
        ).order_by(Team.elo_rating.desc()).limit(limit).all()

        return [
            {
                'rank': i + 1,
                'name': team.name,
                'elo': team.elo_rating or 1500,
                'season': team.elo_season,
                'updated_at': team.elo_updated_at.isoformat() if team.elo_updated_at else None
            }
            for i, team in enumerate(teams)
        ]

    def get_elo_for_prediction(self, team_name: str, competition_name: str) -> float:
        """获取用于预测的ELO

        直接返回球队的基础ELO（联赛+杯赛调整后的综合值）
        """
        team = self.db.query(Team).filter(Team.name == team_name).first()
        if not team:
            return 1500.0

        return team.elo_rating or 1500.0
