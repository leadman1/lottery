"""
每日2串1系统 + 历史规律预测源 单元测试
"""
import os
import sys
import sqlite3
import math
import pytest
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 确保所有模型注册到 Base（parlay_records 表）
from app.models import team, odds, prediction, parlay_record  # noqa: F401

import app.services.history_pattern as hp
from app.services.daily_parlay import DailyParlayService, DailyParlayConfig
from app.models.team import Team, Match, MatchStatus
from app.models.odds import Odds
from app.models.prediction import Prediction
from app.models.parlay_record import ParlayRecord


# ============================================================
# 回本追盈投入公式
# ============================================================

class TestRecoveryStake:
    def setup_method(self):
        self.service = DailyParlayService()
        self.service.config = DailyParlayConfig(
            bet_mode="recovery", base_stake=10.0, target_profit=1.0, max_round_losses=8
        )

    def test_first_bet_base_stake(self):
        """首轮无亏损：投入 = max(10, ceil(1/3.0)=1) = 10"""
        stake, rid, idx, loss = self.service._calc_bet(
            3.0, {"continue_round": False, "round_id": 1, "round_index": 1, "cumulative_loss": 0.0}
        )
        assert stake == 10.0
        assert loss == 0.0

    def test_stake_covers_loss(self):
        """累计亏损30，赔率2.0：投入 = ceil(31/2) = 16，命中32 > 30 回本"""
        stake, _, _, loss = self.service._calc_bet(
            2.0, {"continue_round": True, "round_id": 1, "round_index": 4, "cumulative_loss": 30.0}
        )
        assert stake == 16.0
        assert stake * 2.0 - 30.0 > 0
        assert loss == 30.0

    def test_stake_small_odds_high_loss(self):
        """累计亏损10，赔率3.0：ceil(11/3)=4 < 基础额 → 取10"""
        stake, _, _, _ = self.service._calc_bet(
            3.0, {"continue_round": True, "round_id": 1, "round_index": 2, "cumulative_loss": 10.0}
        )
        assert stake == 10.0
        assert stake * 3.0 - 10.0 > 0

    def test_fixed_mode_stake(self):
        """固定模式：始终基础金额"""
        self.service.config.bet_mode = "fixed"
        stake, _, idx, loss = self.service._calc_bet(
            5.0, {"continue_round": True, "round_id": 3, "round_index": 5, "cumulative_loss": 40.0}
        )
        assert stake == 10.0
        assert idx == 1
        assert loss == 0.0


# ============================================================
# 轮次状态机（需数据库）
# ============================================================

def _add_recovery_record(db, round_id, status, stake=10.0, bet_date="2026-08-01"):
    r = ParlayRecord(
        combo_id=f"t_{round_id}_{status}_{datetime.now().microsecond}_{stake}",
        combo_type="daily_2x1",
        total_odds=3.0,
        confidence=0.6,
        matches=[],
        status=status,
        stake=stake,
        bet_date=bet_date,
        bet_mode="recovery",
        round_id=round_id,
        round_index=1,
        cumulative_loss=0.0,
        round_result="ongoing",
    )
    db.add(r)
    db.commit()
    return r


class TestRoundStateMachine:
    def test_new_round_when_empty(self, test_db):
        service = DailyParlayService()
        state = service._resolve_round_state(test_db)
        assert state["round_id"] == 1
        assert state["round_index"] == 1
        assert state["cumulative_loss"] == 0.0

    def test_continue_round_after_losses(self, test_db):
        service = DailyParlayService()
        _add_recovery_record(test_db, 1, "lost", stake=10.0)
        _add_recovery_record(test_db, 1, "lost", stake=12.0)
        state = service._resolve_round_state(test_db)
        assert state["continue_round"] is True
        assert state["round_id"] == 1
        assert state["round_index"] == 3
        assert state["cumulative_loss"] == 22.0

    def test_new_round_after_win(self, test_db):
        service = DailyParlayService()
        _add_recovery_record(test_db, 1, "lost", stake=10.0)
        _add_recovery_record(test_db, 1, "won", stake=10.0)
        state = service._resolve_round_state(test_db)
        assert state["continue_round"] is False
        assert state["round_id"] == 2
        assert state["cumulative_loss"] == 0.0

    def test_new_round_after_stop_loss(self, test_db):
        """连黑达到止损上限（默认8单）→ 开启新轮"""
        service = DailyParlayService()
        service.config = DailyParlayConfig(max_round_losses=8)
        for i in range(8):
            _add_recovery_record(test_db, 1, "lost", stake=10.0 + i)
        state = service._resolve_round_state(test_db)
        assert state["continue_round"] is False
        assert state["round_id"] == 2
        assert state["cumulative_loss"] == 0.0


# ============================================================
# 生成与结算（需数据库）
# ============================================================

def _setup_today_matches(db, n=2, day_offset=0):
    """创建当天的球队/比赛/预测/赔率"""
    match_time = datetime.now() + timedelta(days=day_offset)
    created = []
    for i in range(n):
        home = Team(name=f"主队{i}", league="英超")
        away = Team(name=f"客队{i}", league="法甲")
        db.add(home)
        db.add(away)
        db.flush()
        m = Match(
            league="英超" if i == 0 else "西甲",
            home_team_id=home.id,
            away_team_id=away.id,
            match_time=match_time + timedelta(hours=i),
            status=MatchStatus.SCHEDULED,
        )
        db.add(m)
        db.flush()
        db.add(Odds(
            match_id=m.id, bookmaker="测试",
            home_win=1.8 + i * 0.2, draw=3.5, away_win=4.2,
        ))
        db.add(Prediction(
            match_id=m.id, model_version="test",
            home_win_prob=0.6 - i * 0.05, draw_prob=0.22, away_win_prob=0.18 + i * 0.05,
            confidence=0.62 - i * 0.03, recommendation="主胜",
        ))
        created.append(m)
    db.commit()
    return created


class TestGenerateAndSettle:
    def test_generate_creates_record(self, test_db):
        _setup_today_matches(test_db, n=3)
        service = DailyParlayService()
        result = service.generate_daily_parlay(test_db, datetime.now().strftime("%Y-%m-%d"))
        assert result["generated"] is True
        rec = result["record"]
        assert rec["status"] == "pending"
        assert rec["stake"] == 10.0
        assert len(rec["matches"]) == 2
        assert abs(rec["total_odds"] - rec["matches"][0]["odds"] * rec["matches"][1]["odds"]) < 0.01

    def test_generate_idempotent(self, test_db):
        _setup_today_matches(test_db, n=2)
        service = DailyParlayService()
        d = datetime.now().strftime("%Y-%m-%d")
        r1 = service.generate_daily_parlay(test_db, d)
        r2 = service.generate_daily_parlay(test_db, d)
        assert r1["generated"] is True
        assert r2["generated"] is False

    def test_generate_insufficient_matches(self, test_db):
        _setup_today_matches(test_db, n=1)
        service = DailyParlayService()
        result = service.generate_daily_parlay(test_db, datetime.now().strftime("%Y-%m-%d"))
        assert result["generated"] is False

    def test_settle_win_and_loss(self, test_db):
        matches = _setup_today_matches(test_db, n=2)
        service = DailyParlayService()
        service.generate_daily_parlay(test_db, datetime.now().strftime("%Y-%m-%d"))

        # 让两场比赛都结束且主胜（预测方向为主胜）
        for m in matches:
            m.home_score = 2
            m.away_score = 0
            m.status = MatchStatus.FINISHED
        test_db.commit()

        result = service.settle_pending(test_db)
        assert result["settled_count"] == 1
        rec = test_db.query(ParlayRecord).first()
        assert rec.status == "won"
        assert abs(rec.profit - rec.stake * (rec.total_odds - 1)) < 0.01

    def test_settle_loss_when_one_leg_fails(self, test_db):
        matches = _setup_today_matches(test_db, n=2)
        service = DailyParlayService()
        service.generate_daily_parlay(test_db, datetime.now().strftime("%Y-%m-%d"))

        matches[0].home_score, matches[0].away_score = 2, 0  # 命中
        matches[1].home_score, matches[1].away_score = 0, 1  # 未中
        for m in matches:
            m.status = MatchStatus.FINISHED
        test_db.commit()

        service.settle_pending(test_db)
        rec = test_db.query(ParlayRecord).first()
        assert rec.status == "lost"
        assert rec.profit == -rec.stake

    def test_settle_waits_for_unfinished(self, test_db):
        matches = _setup_today_matches(test_db, n=2)
        service = DailyParlayService()
        service.generate_daily_parlay(test_db, datetime.now().strftime("%Y-%m-%d"))
        # 只有一场结束
        matches[0].home_score, matches[0].away_score = 1, 0
        matches[0].status = MatchStatus.FINISHED
        test_db.commit()

        result = service.settle_pending(test_db)
        assert result["settled_count"] == 0


# ============================================================
# 四源融合权重
# ============================================================

class TestFourSourceFusion:
    def test_fusion_with_history(self):
        from app.services.prediction_engine import PredictionEngine
        engine = PredictionEngine()
        # 三源均指向主胜，历史规律指向客胜
        elo = {"home": 1.0, "draw": 0.0, "away": 0.0}
        market = {"home": 1.0, "draw": 0.0, "away": 0.0}
        poisson = {"home": 1.0, "draw": 0.0, "away": 0.0}
        history = {"home": 0.0, "draw": 0.0, "away": 1.0}

        with_hist = engine._three_source_fusion(elo, market, poisson, history)
        without_hist = engine._three_source_fusion(elo, market, poisson, None)

        # 归一化
        assert abs(sum(with_hist.values()) - 1.0) < 1e-6
        # 历史源稀释了主胜概率
        assert with_hist["home"] < without_hist["home"]
        assert with_hist["away"] > without_hist["away"]
        # 历史权重默认0.15：主胜 = 0.85, 客胜 = 0.15
        assert abs(with_hist["home"] - 0.85) < 1e-6
        assert abs(with_hist["away"] - 0.15) < 1e-6

    def test_fusion_fallback_without_history(self):
        from app.services.prediction_engine import PredictionEngine
        engine = PredictionEngine()
        elo = {"home": 0.5, "draw": 0.25, "away": 0.25}
        market = {"home": 0.5, "draw": 0.25, "away": 0.25}
        poisson = {"home": 0.5, "draw": 0.25, "away": 0.25}
        r = engine._three_source_fusion(elo, market, poisson, None)
        assert abs(r["home"] - 0.5) < 1e-6
        assert abs(r["draw"] - 0.25) < 1e-6


# ============================================================
# 历史规律预测源（临时历史库）
# ============================================================

def _make_tmp_history_db(tmp_path, home_wins, draws, away_wins, odd_home=1.5, season="2025"):
    db_path = str(tmp_path / "hist.db")
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute(
        "CREATE TABLE matches (id INTEGER PRIMARY KEY, season TEXT, match_date TEXT, "
        "home_team TEXT, away_team TEXT, score_home INTEGER, score_away INTEGER, "
        "odd_home REAL, odd_draw REAL, odd_away REAL)"
    )
    rows = []
    for i in range(home_wins):
        rows.append((season, "2025-01-01", "TeamA", "TeamB", 2, 0, odd_home, 4.0, 6.0))
    for i in range(draws):
        rows.append((season, "2025-01-02", "TeamC", "TeamD", 1, 1, odd_home, 4.0, 6.0))
    for i in range(away_wins):
        rows.append((season, "2025-01-03", "TeamE", "TeamF", 0, 2, odd_home, 4.0, 6.0))
    c.executemany(
        "INSERT INTO matches (season, match_date, home_team, away_team, score_home, score_away, "
        "odd_home, odd_draw, odd_away) VALUES (?,?,?,?,?,?,?,?,?)", rows
    )
    conn.commit()
    conn.close()
    return db_path


class TestHistoryPattern:
    def setup_method(self):
        hp._cache.clear()

    def test_odds_range_source(self, tmp_path, monkeypatch):
        """赔率区间样本≥30 → odds_range 来源"""
        db_path = _make_tmp_history_db(tmp_path, home_wins=25, draws=5, away_wins=5)
        monkeypatch.setattr(hp, "find_history_db", lambda league: db_path)
        r = hp.get_match_pattern("测试联赛", "TeamA", "TeamB", 1.5, 4.0, 6.0)
        assert r is not None
        assert r["source"].startswith("odds_range")
        assert r["sample_count"] == 35
        # 历史数据主胜占优，概率排序应保持 home > draw/away
        assert r["home"] > r["draw"]
        assert r["home"] > r["away"]

    def test_fallback_to_baseline(self, tmp_path, monkeypatch):
        """赔率区间样本<30 但联赛总样本≥20 → league_baseline"""
        # 区间内仅10场（odd_home=1.5），区间外15场（odd_home=3.0）
        db_path = _make_tmp_history_db(tmp_path, home_wins=10, draws=0, away_wins=0, odd_home=1.5)
        conn = sqlite3.connect(db_path)
        for i in range(15):
            conn.execute(
                "INSERT INTO matches (season, match_date, home_team, away_team, score_home, score_away, "
                "odd_home, odd_draw, odd_away) VALUES ('2025','2025-02-01','X','Y',1,1,3.0,3.2,2.5)"
            )
        conn.commit()
        conn.close()
        hp._cache.clear()
        monkeypatch.setattr(hp, "find_history_db", lambda league: db_path)
        r = hp.get_match_pattern("测试联赛", "TeamA", "TeamB", 1.5, 4.0, 6.0)
        assert r is not None
        assert r["source"] == "league_baseline"
        assert r["sample_count"] == 25

    def test_none_when_too_few_samples(self, tmp_path, monkeypatch):
        """总样本<20 → None（不启用第四源）"""
        db_path = _make_tmp_history_db(tmp_path, home_wins=5, draws=3, away_wins=2)
        monkeypatch.setattr(hp, "find_history_db", lambda league: db_path)
        r = hp.get_match_pattern("测试联赛", "TeamA", "TeamB", 1.5, 4.0, 6.0)
        assert r is None

    def test_none_when_no_db(self, monkeypatch):
        monkeypatch.setattr(hp, "find_history_db", lambda league: None)
        assert hp.get_match_pattern("不存在的联赛", "A", "B", 2.0, 3.0, 3.5) is None

    def test_probability_normalized(self, tmp_path, monkeypatch):
        db_path = _make_tmp_history_db(tmp_path, home_wins=20, draws=10, away_wins=5)
        monkeypatch.setattr(hp, "find_history_db", lambda league: db_path)
        r = hp.get_match_pattern("测试联赛", "TeamA", "TeamB", 1.5, 4.0, 6.0)
        assert r is not None
        assert abs(r["home"] + r["draw"] + r["away"] - 1.0) < 1e-6
