"""
DynamicElo 模块单元测试
测试动态ELO计算服务的核心功能
"""
import pytest
from datetime import datetime
from app.services.dynamic_elo import (
    DynamicEloCalculator,
    classify_competition,
    HOME_ADVANTAGE,
    LEAGUE_K_VALUES,
    CUP_WIN_ADJUSTMENT,
    CUP_LOSS_ADJUSTMENT,
)


class TestClassifyCompetition:
    """测试赛事分类函数"""

    def test_classify_league_korean(self):
        """测试K联赛分类"""
        assert classify_competition("K联赛") == "league"
        assert classify_competition("韩K联") == "league"
        assert classify_competition("K1") == "league"

    def test_classify_league_norwegian(self):
        """测试挪超分类"""
        assert classify_competition("挪超") == "league"
        assert classify_competition("Eliteserien") == "league"

    def test_classify_league_swedish(self):
        """测试瑞典超分类"""
        assert classify_competition("瑞典超") == "league"
        assert classify_competition("Allsvenskan") == "league"

    def test_classify_league_epl(self):
        """测试英超分类"""
        assert classify_competition("英超") == "league"
        assert classify_competition("Premier League") == "league"
        assert classify_competition("EPL") == "league"

    def test_classify_cup_ucl(self):
        """测试欧冠分类 - 使用中文关键词"""
        assert classify_competition("杯赛") == "cup"
        assert classify_competition("冠军杯") == "cup"
        assert classify_competition("欧洲冠军杯") == "cup"

    def test_classify_cup_uel(self):
        """测试欧联分类 - 使用中文关键词"""
        assert classify_competition("欧罗巴杯") == "cup"
        assert classify_competition("欧联杯") == "cup"

    def test_classify_cup_generic(self):
        """测试通用杯赛分类"""
        assert classify_competition("杯赛") == "cup"
        assert classify_competition("足总杯") == "cup"
        assert classify_competition("国王杯") == "cup"
        assert classify_competition("亚冠") == "cup"

    def test_classify_empty_string(self):
        """测试空字符串返回默认联赛"""
        assert classify_competition("") == "league"
        assert classify_competition(None) == "league"

    def test_classify_case_insensitive(self):
        """测试大小写不敏感"""
        assert classify_competition("K联赛") == "league"
        assert classify_competition("K LEAGUE") == "league"


class TestDynamicEloCalculator:
    """测试 DynamicEloCalculator 类"""

    def test_get_k_value_k_league(self):
        """测试K联赛K值获取"""
        from app.database import SessionLocal
        db = SessionLocal()
        try:
            calc = DynamicEloCalculator(db)
            assert calc._get_k_value("K联赛") == LEAGUE_K_VALUES['k_league']
            assert calc._get_k_value("K1") == LEAGUE_K_VALUES['k_league']
        finally:
            db.close()

    def test_get_k_value_norwegian_league(self):
        """测试挪超K值获取 - 使用完整名称匹配"""
        from app.database import SessionLocal
        db = SessionLocal()
        try:
            calc = DynamicEloCalculator(db)
            # 使用完整名称匹配 eliteserien
            assert calc._get_k_value("eliteserien") == LEAGUE_K_VALUES['eliteserien']
            # 测试K联赛
            assert calc._get_k_value("k_league") == LEAGUE_K_VALUES['k_league']
        finally:
            db.close()

    def test_get_k_value_swedish_league(self):
        """测试瑞典超K值获取 - 使用完整名称匹配"""
        from app.database import SessionLocal
        db = SessionLocal()
        try:
            calc = DynamicEloCalculator(db)
            # 使用完整名称匹配 allsvenskan
            assert calc._get_k_value("allsvenskan") == LEAGUE_K_VALUES['allsvenskan']
        finally:
            db.close()

    def test_get_k_value_default(self):
        """测试默认K值获取"""
        from app.database import SessionLocal
        db = SessionLocal()
        try:
            calc = DynamicEloCalculator(db)
            assert calc._get_k_value("未知联赛") == LEAGUE_K_VALUES['default']
        finally:
            db.close()

    def test_calculate_expected_score_home(self):
        """测试主场预期得分计算"""
        from app.database import SessionLocal
        db = SessionLocal()
        try:
            calc = DynamicEloCalculator(db)
            # 主队ELO=1500, 客队ELO=1500, 主场优势+65
            expected = calc._calculate_expected_score(1500, 1500, is_home=True)
            assert 0.55 < expected < 0.65  # 主场应有约60%胜率
        finally:
            db.close()

    def test_calculate_expected_score_away(self):
        """测试客场预期得分计算"""
        from app.database import SessionLocal
        db = SessionLocal()
        try:
            calc = DynamicEloCalculator(db)
            # 主队ELO=1500, 客队ELO=1500, 主场优势+65加到主队
            expected = calc._calculate_expected_score(1500, 1500, is_home=False)
            assert 0.35 < expected < 0.45  # 客队应有约40%胜率
        finally:
            db.close()

    def test_calculate_expected_score_elo_diff(self):
        """测试ELO差影响预期得分"""
        from app.database import SessionLocal
        db = SessionLocal()
        try:
            calc = DynamicEloCalculator(db)
            # 主队ELO=1600, 客队ELO=1400
            expected_home = calc._calculate_expected_score(1600, 1400, is_home=True)
            expected_away = calc._calculate_expected_score(1400, 1600, is_home=False)
            # 主场强队应有更高预期
            assert expected_home > 0.7
            assert expected_away < 0.3
        finally:
            db.close()

    def test_get_match_result_home_win(self):
        """测试主队获胜结果"""
        from app.database import SessionLocal
        db = SessionLocal()
        try:
            calc = DynamicEloCalculator(db)
            assert calc._get_match_result(2, 1, is_home=True) == 1.0
            assert calc._get_match_result(2, 1, is_home=False) == 0.0
        finally:
            db.close()

    def test_get_match_result_away_win(self):
        """测试客队获胜结果"""
        from app.database import SessionLocal
        db = SessionLocal()
        try:
            calc = DynamicEloCalculator(db)
            assert calc._get_match_result(1, 2, is_home=True) == 0.0
            assert calc._get_match_result(1, 2, is_home=False) == 1.0
        finally:
            db.close()

    def test_get_match_result_draw(self):
        """测试平局结果"""
        from app.database import SessionLocal
        db = SessionLocal()
        try:
            calc = DynamicEloCalculator(db)
            assert calc._get_match_result(1, 1, is_home=True) == 0.5
            assert calc._get_match_result(1, 1, is_home=False) == 0.5
        finally:
            db.close()


class TestEloUpdateLeague:
    """测试联赛ELO更新功能"""

    def test_update_elo_league_home_win(self, test_db):
        """测试联赛主队获胜ELO更新"""
        calc = DynamicEloCalculator(test_db)

        # 记录初始ELO（均为1500）
        initial_home_elo = 1500.0
        initial_away_elo = 1500.0

        # 主队获胜更新
        result = calc.update_elo_from_result(
            home_team_name="Home FC",
            away_team_name="Away United",
            home_score=2,
            away_score=1,
            league="K联赛",
            season="2026",
        )

        assert result['success'] is True
        assert result['competition_type'] == 'league'
        assert result['home_team']['old_elo'] == initial_home_elo
        assert result['away_team']['old_elo'] == initial_away_elo
        # 主队获胜应该增加ELO
        assert result['home_team']['new_elo'] > initial_home_elo
        # 客队失败应该减少ELO
        assert result['away_team']['new_elo'] < initial_away_elo

    def test_update_elo_league_away_win(self, test_db):
        """测试联赛客队获胜ELO更新"""
        calc = DynamicEloCalculator(test_db)

        # 客队获胜更新
        result = calc.update_elo_from_result(
            home_team_name="Home FC",
            away_team_name="Away United",
            home_score=0,
            away_score=2,
            league="K联赛",
            season="2026",
        )

        assert result['success'] is True
        assert result['competition_type'] == 'league'
        # 客队获胜应该增加ELO
        assert result['away_team']['new_elo'] > result['away_team']['old_elo']
        # 主队失败应该减少ELO
        assert result['home_team']['new_elo'] < result['home_team']['old_elo']

    def test_update_elo_league_draw(self, test_db):
        """测试联赛平局ELO更新"""
        calc = DynamicEloCalculator(test_db)

        result = calc.update_elo_from_result(
            home_team_name="Home FC",
            away_team_name="Away United",
            home_score=1,
            away_score=1,
            league="K联赛",
            season="2026",
        )

        assert result['success'] is True
        # 平局时双方ELO变化应该相反（胜方加，负方减）
        home_change = result['home_team']['change']
        away_change = result['away_team']['change']
        # 如果初始ELO相同，平局变化应该接近
        assert abs(home_change + away_change) < 0.1  # 总变化接近0

    def test_update_elo_league_expected_score(self, test_db):
        """测试预期得分对ELO变化的影响"""
        calc = DynamicEloCalculator(test_db)

        # 创建ELO差距较大的两队
        result = calc.update_elo_from_result(
            home_team_name="Strong Home",
            away_team_name="Weak Away",
            home_score=1,  # 主队小胜
            away_score=0,
            league="K联赛",
            season="2026",
        )

        assert result['success'] is True
        # 主队预期胜率高，实际赢了增加少（但仍然是正数）
        # 客队预期胜率低，输了减少多（是负数）
        assert result['home_team']['change'] > 0  # 主队获胜ELO增加
        assert result['away_team']['change'] < 0  # 客队失败ELO减少


class TestEloUpdateCup:
    """测试杯赛ELO微调功能"""

    def test_update_elo_cup_home_win(self, test_db):
        """测试杯赛主队获胜ELO微调"""
        calc = DynamicEloCalculator(test_db)

        result = calc.update_elo_from_result(
            home_team_name="Home FC",
            away_team_name="Away United",
            home_score=2,
            away_score=1,
            league="欧冠杯赛",
            season="2026",
        )

        assert result['success'] is True
        assert result['competition_type'] == 'cup'
        # 杯赛获胜应该 +5
        assert result['home_team']['change'] == CUP_WIN_ADJUSTMENT
        # 杯赛失败应该 -5
        assert result['away_team']['change'] == CUP_LOSS_ADJUSTMENT

    def test_update_elo_cup_away_win(self, test_db):
        """测试杯赛客队获胜ELO微调"""
        calc = DynamicEloCalculator(test_db)

        result = calc.update_elo_from_result(
            home_team_name="Home FC",
            away_team_name="Away United",
            home_score=0,
            away_score=1,
            league="欧联杯",
            season="2026",
        )

        assert result['success'] is True
        assert result['competition_type'] == 'cup'
        assert result['home_team']['change'] == CUP_LOSS_ADJUSTMENT
        assert result['away_team']['change'] == CUP_WIN_ADJUSTMENT

    def test_update_elo_cup_draw(self, test_db):
        """测试杯赛平局ELO微调"""
        calc = DynamicEloCalculator(test_db)

        result = calc.update_elo_from_result(
            home_team_name="Home FC",
            away_team_name="Away United",
            home_score=1,
            away_score=1,
            league="杯赛",
            season="2026",
        )

        assert result['success'] is True
        assert result['competition_type'] == 'cup'
        # 平局不加不减
        assert result['home_team']['change'] == 0
        assert result['away_team']['change'] == 0


class TestEloHistory:
    """测试ELO历史记录功能"""

    def test_record_elo_history(self, test_db):
        """测试ELO历史记录"""
        from app.models.team import Team, TeamEloHistory

        calc = DynamicEloCalculator(test_db)

        # 先创建球队
        result = calc.update_elo_from_result(
            home_team_name="History Test Home",
            away_team_name="History Test Away",
            home_score=2,
            away_score=0,
            league="K联赛",
            season="2026",
        )

        assert result['success'] is True

        # 检查历史记录是否创建
        home_team = test_db.query(Team).filter(Team.name == "History Test Home").first()
        assert home_team is not None

        history = test_db.query(TeamEloHistory).filter(
            TeamEloHistory.team_id == home_team.id
        ).first()
        assert history is not None
        assert history.season == "2026"


class TestGetTeamElo:
    """测试获取球队ELO功能"""

    def test_get_team_elo_exists(self, test_db):
        """测试获取已存在球队的ELO"""
        calc = DynamicEloCalculator(test_db)

        # 先创建球队
        calc.update_elo_from_result(
            home_team_name="Get Test Team",
            away_team_name="Opponent",
            home_score=2,
            away_score=1,
            league="K联赛",
            season="2026",
        )

        # 获取ELO
        elo_info = calc.get_team_elo("Get Test Team")
        assert elo_info is not None
        assert elo_info['name'] == "Get Test Team"
        assert 'elo' in elo_info
        assert 'season' in elo_info

    def test_get_team_elo_not_exists(self, test_db):
        """测试获取不存在球队的ELO"""
        calc = DynamicEloCalculator(test_db)
        elo_info = calc.get_team_elo("Non-existent Team")
        assert elo_info is None


class TestBatchUpdate:
    """测试批量更新功能"""

    def test_batch_update_multiple_matches(self, test_db):
        """测试批量更新多场比赛"""
        calc = DynamicEloCalculator(test_db)

        results = [
            {
                'home_team': 'Batch Home 1',
                'away_team': 'Batch Away 1',
                'home_score': 2,
                'away_score': 1,
            },
            {
                'home_team': 'Batch Home 2',
                'away_team': 'Batch Away 2',
                'home_score': 0,
                'away_score': 2,
            },
            {
                'home_team': 'Batch Home 3',
                'away_team': 'Batch Away 3',
                'home_score': 1,
                'away_score': 1,
            },
        ]

        batch_result = calc.batch_update_from_results(results, "K联赛", "2026")

        assert batch_result['total'] == 3
        assert batch_result['updated'] == 3
        assert len(batch_result['errors']) == 0


class TestLeagueRankings:
    """测试联赛排名功能"""

    def test_get_league_rankings(self, test_db):
        """测试获取联赛ELO排名"""
        from app.models.team import Team
        calc = DynamicEloCalculator(test_db)

        # 创建多支球队
        teams = [
            ("Strong Team", 1650),
            ("Medium Team", 1500),
            ("Weak Team", 1350),
        ]

        for name, elo in teams:
            calc._get_or_create_team(name, "K联赛")
            team = test_db.query(Team).filter(Team.name == name).first()
            team.elo_rating = elo
            test_db.commit()

        # 获取排名
        rankings = calc.get_league_rankings("K联赛", limit=10)

        assert len(rankings) == 3
        assert rankings[0]['name'] == "Strong Team"  # 第一名
        assert rankings[0]['elo'] == 1650
        assert rankings[2]['name'] == "Weak Team"  # 最后一名
