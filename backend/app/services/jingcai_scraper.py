"""
竞彩足球比赛采集系统 v4 - 全量采集版
====================================
数据源: 中国体彩官方 API (sporttery.cn)
采集内容:
1. 比赛列表 + 全部玩法赔率 (胜平负/让球/比分/总进球/半全场)
2. 特征分析 (场均进球/失球/主客场统计)
3. 历史交锋记录
4. 比赛近况 (双方近期战绩)
5. 伤停信息
6. 支持率 (投注比例)
7. 赔率变化历史
8. 积分榜 / 射手信息 / 未来赛程
"""

import logging
import asyncio
from datetime import datetime, date, timedelta
from typing import Optional

import httpx
from sqlalchemy.orm import Session

from app.models.team import Team, Match, MatchStatus
from app.models.odds import (
    Odds, OddsHistory, MatchFeature, HeadToHead,
    RecentForm, InjurySuspension, MatchAnalysis,
)
from app.services.dynamic_elo import DynamicEloCalculator
from app.services.prediction_engine import PredictionEngine, MODEL_VERSION

logger = logging.getLogger(__name__)

# ============================================
# 竞彩官方 API 配置
# ============================================
BASE = "https://webapi.sporttery.cn/gateway"

API = {
    "match_list":     f"{BASE}/uniform/football/getMatchCalculatorV1.qry",
    "match_head":     f"{BASE}/uniform/football/getMatchHeadV1.qry",
    "feature":        f"{BASE}/uniform/football/getMatchFeatureV1.qry",
    "history":        f"{BASE}/uniform/football/getResultHistoryV1.qry",
    "recent_form":    f"{BASE}/uniform/football/getMatchResultV1.qry",
    "injury":         f"{BASE}/uniform/football/getInjurySuspensionV1.qry",
    "player":         f"{BASE}/uniform/football/getMatchPlayerV1.qry",
    "odds_history":   f"{BASE}/uniform/football/getOddsHistoryV1.qry",
    "support_rate":   f"{BASE}/jc/common/getSupportRateV1.qry",
    "standings":      f"{BASE}/uniform/football/getMatchTablesV2.qry",
    "future":         f"{BASE}/uniform/football/getFutureMatchesV1.qry",
    "match_result":   f"{BASE}/uniform/football/getUniformMatchResultV1.qry",  # 赛果开奖
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://www.sporttery.cn/",
}

# 联赛名称标准化
LEAGUE_MAP = {
    "英超": "英超", "西甲": "西甲", "德甲": "德甲", "意甲": "意甲", "法甲": "法甲",
    "欧冠": "欧冠", "欧联": "欧联", "欧罗巴": "欧联",
    "中超": "中超", "日职": "日职联", "韩K": "韩K联",
    "巴西甲": "巴甲", "阿甲": "阿甲", "荷甲": "荷甲", "葡超": "葡超",
    "美职": "美职联", "世俱杯": "世俱杯", "世界杯": "世界杯",
    "欧洲杯": "欧洲杯", "亚洲杯": "亚洲杯",
}


def std_league(name: str) -> str:
    if not name:
        return "其他"
    for k, v in LEAGUE_MAP.items():
        if k in name:
            return v
    return name[:10] if len(name) > 10 else name


class JingcaiScraper:
    """竞彩足球全量采集器"""

    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30, headers=HEADERS, follow_redirects=True)

    async def close(self):
        await self.client.aclose()

    async def _get(self, url: str, params: dict) -> Optional[dict]:
        """通用 GET 请求"""
        try:
            r = await self.client.get(url, params=params)
            r.raise_for_status()
            d = r.json()
            if d.get("success") and d.get("value") is not None:
                return d["value"]
            return None
        except Exception as e:
            logger.debug(f"API请求失败 [{url}]: {e}")
            return None

    def _calculate_half_full_result(self, half_score: str, win_flag: str) -> str:
        """计算半全场结果"""
        if not half_score or ":" not in half_score:
            return ""
        try:
            h_half, a_half = map(int, half_score.split(":"))
            # 判断半场结果
            if h_half > a_half:
                half_result = "H"  # 主队半场领先
            elif h_half < a_half:
                half_result = "A"  # 客队半场领先
            else:
                half_result = "D"  # 半场平局
            # 全场结果使用win_flag
            full_result = win_flag or ""
            # 组合半全场: HH, HD, HA, DH, DD, DA, AH, AD, AA
            return half_result + full_result
        except (ValueError, TypeError):
            return ""

    # ============================================
    # 1. 比赛列表 + 全部赔率
    # ============================================

    async def fetch_match_list(self) -> list[dict]:
        """采集比赛列表 + 全部玩法赔率"""
        value = await self._get(API["match_list"], {
            "channel": "c",
            "poolCode": "hhad,had,crs,ttg,hafu",
        })
        if not value:
            return []

        results = []
        for dg in value.get("matchInfoList") or []:
            biz_date = dg.get("businessDate", "")
            # 从日期提取期次 2026-08-11 -> 260811
            period = self._extract_period(biz_date)
            for m in dg.get("subMatchList") or []:
                try:
                    parsed = self._parse_match(m, biz_date, period)
                    if parsed:
                        results.append(parsed)
                except Exception as e:
                    logger.debug(f"解析比赛失败: {e}")
        return results

    def _extract_period(self, biz_date: str) -> str:
        """从日期字符串提取期次 如 2026-08-11 -> 260811"""
        if not biz_date or len(biz_date) < 10:
            return ""
        # 格式: 2026-08-11
        try:
            parts = biz_date.split("-")
            if len(parts) >= 3:
                year = parts[0][-2:]  # 26
                month = parts[1]      # 08
                day = parts[2]        # 11
                return f"{year}{month}{day}"
        except:
            pass
        return ""

    def _parse_match(self, raw: dict, biz_date: str, period: str = "") -> Optional[dict]:
        """解析单场比赛数据（含全部赔率）"""
        mid = raw.get("matchId")
        if not mid:
            return None

        home = raw.get("homeTeamAbbName") or raw.get("homeTeamAllName") or ""
        away = raw.get("awayTeamAbbName") or raw.get("awayTeamAllName") or ""
        if not home or not away:
            return None

        league = std_league(raw.get("leagueAbbName") or "")

        # 时间
        md = raw.get("matchDate") or biz_date
        mt = raw.get("matchTime") or "00:00:00"
        try:
            dt = datetime.strptime(f"{md} {mt}", "%Y-%m-%d %H:%M:%S")
        except (ValueError, TypeError):
            dt = datetime.combine(date.today(), datetime.min.time())

        # 状态
        st = raw.get("matchStatus") or "Selling"
        status = MatchStatus.FINISHED if st in ("Finished", "Settled") else MatchStatus.SCHEDULED

        # 赔率
        odds = {"source": "竞彩官方"}

        # HAD 胜平负
        had = raw.get("had") or {}
        if isinstance(had, dict):
            odds["home_win"] = self._f(had.get("h"))
            odds["draw"] = self._f(had.get("d"))
            odds["away_win"] = self._f(had.get("a"))

        # HHAD 让球胜平负
        hhad = raw.get("hhad") or {}
        if isinstance(hhad, dict):
            odds["handicap"] = self._f(hhad.get("goalLine"))
            odds["handicap_home"] = self._f(hhad.get("h"))
            odds["handicap_draw"] = self._f(hhad.get("d"))
            odds["handicap_away"] = self._f(hhad.get("a"))

        # CRS 比分赔率
        crs = raw.get("crs") or {}
        if isinstance(crs, dict):
            score_odds = {}
            for k, v in crs.items():
                if k.startswith("s") and not k.endswith("f"):
                    score_odds[k] = self._f(v)
            if score_odds:
                odds["score_odds"] = score_odds

        # TTG 总进球赔率
        ttg = raw.get("ttg") or {}
        if isinstance(ttg, dict):
            tg_odds = {}
            for k, v in ttg.items():
                if k.startswith("s") and not k.endswith("f"):
                    tg_odds[k] = self._f(v)
            if tg_odds:
                odds["total_goals_odds"] = tg_odds

        # HAFU 半全场赔率
        hafu = raw.get("hafu") or {}
        if isinstance(hafu, dict):
            hf_odds = {}
            for k, v in hafu.items():
                if not k.endswith("f"):
                    hf_odds[k] = self._f(v)
            if hf_odds:
                odds["half_full_odds"] = hf_odds

        return {
            "external_id": f"jc_{mid}",
            "match_id": mid,
            "match_num": raw.get("matchNumStr", ""),
            "period": period,
            "league": league,
            "home_team": home,
            "away_team": away,
            "match_time": dt,
            "match_date": date.fromisoformat(biz_date) if biz_date else date.today(),
            "status": status,
            "odds": odds,
        }

    # ============================================
    # 2. 特征分析
    # ============================================

    async def fetch_feature(self, match_id: int) -> Optional[dict]:
        value = await self._get(API["feature"], {
            "sportteryMatchId": str(match_id), "termLimits": "10"
        })
        return value

    # ============================================
    # 3. 历史交锋
    # ============================================

    async def fetch_history(self, match_id: int) -> Optional[dict]:
        value = await self._get(API["history"], {
            "sportteryMatchId": str(match_id),
            "termLimits": "10",
            "tournamentFlag": "0",
            "homeAwayFlag": "0",
        })
        return value

    # ============================================
    # 4. 比赛近况
    # ============================================

    async def fetch_recent_form(self, match_id: int) -> Optional[dict]:
        value = await self._get(API["recent_form"], {
            "sportteryMatchId": str(match_id),
            "termLimits": "10",
            "tournamentFlag": "0",
            "homeAwayFlag": "0",
        })
        return value

    # ============================================
    # 5. 伤停信息
    # ============================================

    async def fetch_injury(self, match_id: int) -> Optional[dict]:
        return await self._get(API["injury"], {"sportteryMatchId": str(match_id)})

    # ============================================
    # 6. 支持率
    # ============================================

    async def fetch_support_rate(self, match_ids: list[int]) -> Optional[dict]:
        return await self._get(API["support_rate"], {
            "matchIds": ",".join(str(i) for i in match_ids),
            "poolCode": "hhad,had",
            "sportType": "1",
        })

    # ============================================
    # 7. 赔率历史
    # ============================================

    async def fetch_odds_history(self, match_id: int) -> Optional[dict]:
        return await self._get(API["odds_history"], {
            "matchId": str(match_id), "poolCode": "hhad"
        })

    # ============================================
    # 8. 积分榜 / 射手 / 未来赛事
    # ============================================

    async def fetch_standings(self, match_id: int) -> Optional[dict]:
        return await self._get(API["standings"], {"gmMatchId": str(match_id)})

    async def fetch_players(self, match_id: int) -> Optional[dict]:
        return await self._get(API["player"], {
            "sportteryMatchId": str(match_id), "termLimits": "3"
        })

    async def fetch_future(self, match_id: int) -> Optional[dict]:
        return await self._get(API["future"], {
            "sportteryMatchId": str(match_id), "termLimits": "4"
        })

    # ============================================
    # 一键全量采集
    # ============================================

    async def run_daily_collection(self, db: Session, target_date: date = None) -> dict:
        """每日竞彩全量采集"""
        if target_date is None:
            target_date = date.today()

        start = datetime.now()
        logger.info(f"{'='*50}")
        logger.info(f"竞彩全量采集开始 | 日期: {target_date}")
        logger.info(f"{'='*50}")

        try:
            # 1. 采集比赛列表 + 全部赔率
            matches = await self.fetch_match_list()
            if not matches:
                return self._result(target_date, start, success=True, total=0, message="暂无竞彩比赛")

            # 2. 入库比赛 + 赔率
            stats = self._save_matches(db, matches)
            logger.info(f"比赛入库: {stats['new']}新增 {stats['updated']}更新")

            # 3. 采集每场比赛的详情数据
            detail_stats = {"feature": 0, "history": 0, "form": 0, "injury": 0, "analysis": 0}

            for m in matches:
                mid = m.get("match_id")
                if not mid:
                    continue

                # 查找对应的数据库比赛记录
                match_obj = db.query(Match).filter(Match.external_id == m["external_id"]).first()
                if not match_obj:
                    continue

                db_mid = match_obj.id

                # 并发采集所有详情数据
                try:
                    feature, history, form, injury, support, odds_hist, standings, players, future = \
                        await asyncio.gather(
                            self.fetch_feature(mid),
                            self.fetch_history(mid),
                            self.fetch_recent_form(mid),
                            self.fetch_injury(mid),
                            self.fetch_support_rate([mid]),
                            self.fetch_odds_history(mid),
                            self.fetch_standings(mid),
                            self.fetch_players(mid),
                            self.fetch_future(mid),
                        )

                    # 保存特征分析
                    if feature:
                        self._save_feature(db, db_mid, feature)
                        detail_stats["feature"] += 1

                    # 保存历史交锋
                    if history:
                        self._save_history(db, db_mid, history)
                        detail_stats["history"] += 1

                    # 保存比赛近况
                    if form:
                        self._save_form(db, db_mid, form)
                        detail_stats["form"] += 1

                    # 保存伤停信息
                    if injury:
                        self._save_injury(db, db_mid, injury)
                        detail_stats["injury"] += 1

                    # 保存综合分析数据
                    self._save_analysis(db, db_mid, support, odds_hist, standings, players, future)
                    detail_stats["analysis"] += 1

                except Exception as e:
                    logger.debug(f"采集比赛 {mid} 详情失败: {e}")
                    continue

            db.commit()

            elapsed = (datetime.now() - start).total_seconds()
            msg = (f"采集完成: {stats['total']}场, 新增{stats['new']}场, "
                   f"赔率{stats['odds_new']}条 | "
                   f"特征{detail_stats['feature']}, 交锋{detail_stats['history']}, "
                   f"近况{detail_stats['form']}, 伤停{detail_stats['injury']}")

            logger.info(f"全量采集完成 | {elapsed:.1f}s | {msg}")

            # 自动为新采集的比赛生成预测记录
            predict_stats = auto_predict_matches(db, target_date)
            logger.info(f"自动预测: {predict_stats['predicted']}/{predict_stats['total']} 场")

            return {
                "date": target_date.isoformat(),
                "success": True,
                "total": stats["total"],
                "new": stats["new"],
                "updated": stats["updated"],
                "odds_new": stats["odds_new"],
                "odds_updated": stats["odds_updated"],
                "detail_stats": detail_stats,
                "auto_predict": {
                    "total": predict_stats["total"],
                    "predicted": predict_stats["predicted"],
                    "skipped": predict_stats["skipped"],
                    "errors": predict_stats["errors"],
                },
                "message": msg,
                "elapsed_seconds": round(elapsed, 2),
            }

        except Exception as e:
            logger.error(f"全量采集失败: {e}", exc_info=True)
            return self._result(target_date, start, success=False, message=f"采集失败: {e}")

    # ============================================
    # 数据入库方法
    # ============================================

    def _save_matches(self, db: Session, matches: list[dict]) -> dict:
        stats = {"total": len(matches), "new": 0, "updated": 0, "odds_new": 0, "odds_updated": 0}

        for m in matches:
            try:
                home_team = self._ensure_team(db, m["home_team"], m["league"])
                away_team = self._ensure_team(db, m["away_team"], m["league"])

                match = db.query(Match).filter(Match.external_id == m["external_id"]).first()
                if match:
                    match.status = m["status"]
                    match.match_num = m.get("match_num", "")
                    match.period = m.get("period", "")
                    match.updated_at = datetime.now()
                    stats["updated"] += 1
                else:
                    match = Match(
                        league=m["league"],
                        season=self._guess_season(m["match_time"]),
                        round=m.get("match_num", ""),
                        home_team_id=home_team.id,
                        away_team_id=away_team.id,
                        match_time=m["match_time"],
                        status=m["status"],
                        external_id=m["external_id"],
                        match_num=m.get("match_num", ""),
                        period=m.get("period", ""),
                        match_date=m.get("match_date"),
                    )
                    db.add(match)
                    db.flush()
                    stats["new"] += 1

                # 保存赔率
                odds_data = m.get("odds", {})
                if odds_data.get("home_win"):
                    self._save_odds(db, match, odds_data, stats)

            except Exception as e:
                logger.error(f"保存比赛失败 [{m.get('external_id')}]: {e}")
                continue

        db.commit()
        return stats

    def _ensure_team(self, db: Session, name: str, league: str) -> Team:
        team = db.query(Team).filter(Team.name == name).first()
        if not team:
            team = Team(name=name, league=league, elo_rating=1500.0)
            db.add(team)
            db.flush()
        return team

    def _save_odds(self, db: Session, match: Match, odds: dict, stats: dict):
        bk = "竞彩官方"
        existing = db.query(Odds).filter(Odds.match_id == match.id, Odds.bookmaker == bk).first()

        if existing:
            # 记录变化
            if (abs(existing.home_win - odds.get("home_win", 0)) > 0.01 or
                abs(existing.draw - odds.get("draw", 0)) > 0.01 or
                abs(existing.away_win - odds.get("away_win", 0)) > 0.01):
                db.add(OddsHistory(
                    match_id=match.id, bookmaker=bk,
                    home_win=existing.home_win, draw=existing.draw, away_win=existing.away_win,
                    handicap=existing.handicap,
                ))
            # 更新
            existing.home_win = odds.get("home_win", existing.home_win)
            existing.draw = odds.get("draw", existing.draw)
            existing.away_win = odds.get("away_win", existing.away_win)
            existing.handicap = odds.get("handicap", existing.handicap)
            existing.handicap_home = odds.get("handicap_home", existing.handicap_home)
            existing.handicap_draw = odds.get("handicap_draw", existing.handicap_draw)
            existing.handicap_away = odds.get("handicap_away", existing.handicap_away)
            existing.score_odds = odds.get("score_odds", existing.score_odds)
            existing.total_goals_odds = odds.get("total_goals_odds", existing.total_goals_odds)
            existing.half_full_odds = odds.get("half_full_odds", existing.half_full_odds)
            existing.fetched_at = datetime.now()
            stats["odds_updated"] += 1
        else:
            db.add(Odds(
                match_id=match.id, bookmaker=bk,
                home_win=odds.get("home_win", 0),
                draw=odds.get("draw", 0),
                away_win=odds.get("away_win", 0),
                handicap=odds.get("handicap"),
                handicap_home=odds.get("handicap_home"),
                handicap_draw=odds.get("handicap_draw"),
                handicap_away=odds.get("handicap_away"),
                score_odds=odds.get("score_odds"),
                total_goals_odds=odds.get("total_goals_odds"),
                half_full_odds=odds.get("half_full_odds"),
            ))
            stats["odds_new"] += 1

    def _save_feature(self, db: Session, match_id: int, data: dict):
        existing = db.query(MatchFeature).filter(MatchFeature.match_id == match_id).first()
        if existing:
            existing.home_stats = data.get("eachHomeAway", {}).get("homeTeamStats")
            existing.away_stats = data.get("eachHomeAway", {}).get("awayTeamStats")
            existing.goal_avg = data.get("goalAvg")
            existing.loss_goal_avg = data.get("lossGoalAvg")
            existing.same_home_away = data.get("sameHomeAway")
            existing.last_match = data.get("last")
            existing.updated_at = datetime.now()
        else:
            db.add(MatchFeature(
                match_id=match_id,
                home_stats=data.get("eachHomeAway", {}).get("homeTeamStats"),
                away_stats=data.get("eachHomeAway", {}).get("awayTeamStats"),
                goal_avg=data.get("goalAvg"),
                loss_goal_avg=data.get("lossGoalAvg"),
                same_home_away=data.get("sameHomeAway"),
                last_match=data.get("last"),
            ))

    def _save_history(self, db: Session, match_id: int, data: dict):
        # 先清除旧记录
        db.query(HeadToHead).filter(HeadToHead.match_id == match_id).delete()
        # 保存新记录
        for m in data.get("matchList") or []:
            db.add(HeadToHead(
                match_id=match_id,
                match_date=m.get("matchDate"),
                league=m.get("tournamentShortName"),
                home_team=m.get("homeTeamShortName"),
                away_team=m.get("awayTeamShortName"),
                full_score=m.get("fullCourtGoal"),
                half_score=m.get("halfTimeGoal"),
                result=m.get("homeMatchResult"),
                total_goals=self._safe_int(m.get("totalTeamFullCourtGoalCnt")),
            ))
        # 保存统计汇总到第一条（如果有）
        # statistics 在 data.get("statistics") 中

    def _save_form(self, db: Session, match_id: int, data: dict):
        db.query(RecentForm).filter(RecentForm.match_id == match_id).delete()
        for side in ["home", "away"]:
            side_data = data.get(side) or {}
            for m in side_data.get("matchList") or []:
                db.add(RecentForm(
                    match_id=match_id,
                    team_side=side,
                    match_date=m.get("matchDate"),
                    league=m.get("tournamentShortName"),
                    home_team=m.get("homeTeamShortName"),
                    away_team=m.get("awayTeamShortName"),
                    full_score=m.get("fullCourtGoal"),
                    half_score=m.get("halfTimeGoal"),
                    result=m.get("teamMatchResult"),
                    winning_team=m.get("winningTeam"),
                ))

    def _save_injury(self, db: Session, match_id: int, data: dict):
        db.query(InjurySuspension).filter(InjurySuspension.match_id == match_id).delete()
        for side in ["home", "away"]:
            side_data = data.get(side) or {}
            for p in side_data.get("injuriesAndSuspensionsList") or []:
                db.add(InjurySuspension(
                    match_id=match_id,
                    team_side=side,
                    player_name=p.get("personName"),
                    player_number=str(p.get("uniformNo", "")),
                    position=p.get("playerPositionDesc"),
                    is_injured=self._safe_int(p.get("injuryFlag")) or 0,
                    is_suspended=self._safe_int(p.get("suspensionFlag")) or 0,
                    appearances=self._safe_int(p.get("AppearanceCnt")),
                    starts=self._safe_int(p.get("startedMatchCnt")),
                ))

    def _save_analysis(self, db: Session, match_id: int,
                       support, odds_hist, standings, players, future):
        existing = db.query(MatchAnalysis).filter(MatchAnalysis.match_id == match_id).first()

        # 整理支持率
        sr = None
        if support:
            key = f"_{match_id}"
            sr_data = support.get(key) or {}
            sr = {}
            for pool in ["HHAD", "HAD"]:
                pool_data = sr_data.get(pool)
                if pool_data:
                    sr[pool] = {
                        "h_support": pool_data.get("hSupportRate"),
                        "d_support": pool_data.get("dSupportRate"),
                        "a_support": pool_data.get("aSupportRate"),
                        "h_prob": pool_data.get("hProbability"),
                        "d_prob": pool_data.get("dProbability"),
                        "a_prob": pool_data.get("aProbability"),
                        "win_count": pool_data.get("win"),
                        "draw_count": pool_data.get("draw"),
                        "lose_count": pool_data.get("lose"),
                    }

        # 整理赔率历史
        oh = None
        if odds_hist:
            oh = {
                "hhad": odds_hist.get("hhadList", []),
                "had": odds_hist.get("hadList", []),
                "crs": odds_hist.get("crsList", []),
                "ttg": odds_hist.get("ttgList", []),
            }

        # 整理射手
        tp = None
        if players:
            tp = {"home": [], "away": []}
            for side in ["home", "away"]:
                sd = players.get(side) or {}
                for p in sd.get("playerList") or []:
                    tp[side].append({
                        "name": p.get("personName"),
                        "number": p.get("uniformNo"),
                        "position": p.get("playerPositionDesc"),
                        "goals": p.get("goalCnt"),
                        "assists": p.get("assistCnt"),
                        "appearances": p.get("appearanceCnt"),
                        "injury": p.get("injuryFlag"),
                        "suspension": p.get("suspensionFlag"),
                    })

        if existing:
            if sr:
                existing.support_rate = sr
            if oh:
                existing.odds_history = oh
            if standings:
                existing.standings = {"home": standings.get("homeTables"), "away": standings.get("awayTables")}
            if tp:
                existing.top_players = tp
            if future:
                existing.future_matches = future
            existing.updated_at = datetime.now()
        else:
            db.add(MatchAnalysis(
                match_id=match_id,
                support_rate=sr,
                odds_history=oh,
                standings={"home": standings.get("homeTables"), "away": standings.get("awayTables")} if standings else None,
                future_matches=future,
                top_players=tp,
            ))

    # ============================================
    # 工具方法
    # ============================================

    @staticmethod
    def _f(val) -> float:
        try:
            return float(val) if val is not None and val != "" else 0.0
        except (ValueError, TypeError):
            return 0.0

    @staticmethod
    def _safe_int(val) -> Optional[int]:
        try:
            return int(val) if val is not None and val != "" else None
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _safe_float(val) -> Optional[float]:
        """安全转换为float"""
        try:
            if val is None or val == "":
                return None
            # 处理字符串中的+号
            if isinstance(val, str) and val.startswith("+"):
                val = val[1:]
            return float(val)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _guess_season(dt: datetime) -> str:
        y = dt.year
        return f"{y}-{y+1}" if dt.month >= 7 else f"{y-1}-{y}"

    @staticmethod
    def _result(target_date, start, success=True, total=0, message=""):
        return {
            "date": target_date.isoformat(),
            "success": success,
            "total": total,
            "new": 0, "updated": 0, "odds_new": 0,
            "message": message,
            "elapsed_seconds": (datetime.now() - start).total_seconds(),
        }

    # ============================================
    # 预测准确性计算
    # ============================================

    def calculate_prediction_accuracy(self, db: Session, match_id: int) -> dict:
        """计算并更新单场比赛的预测准确性（双维度：预测推荐 + 发现EV）"""
        from app.models.prediction import Prediction

        prediction = db.query(Prediction).filter(
            Prediction.match_id == match_id
        ).first()

        match = db.query(Match).filter(Match.id == match_id).first()

        if not prediction or not match:
            return {"has_prediction": False}

        # 确定实际结果
        if match.home_score > match.away_score:
            actual_result = "home_win"
        elif match.home_score < match.away_score:
            actual_result = "away_win"
        else:
            actual_result = "draw"

        # 维度1：验证预测推荐
        probs = {
            "home_win": prediction.home_win_prob or 0,
            "draw": prediction.draw_prob or 0,
            "away_win": prediction.away_win_prob or 0,
        }
        predicted_result = max(probs, key=probs.get)
        is_correct = (predicted_result == actual_result)
        
        # 更新预测记录
        prediction.is_correct = is_correct
        prediction.updated_at = datetime.now()

        return {
            "has_prediction": True,
            "predicted": predicted_result,
            "actual": actual_result,
            "is_correct": is_correct,
            "confidence": prediction.confidence,
        }

    def calculate_all_accuracy(self, db: Session) -> dict:
        """计算所有已结束比赛的预测准确率"""
        from app.models.prediction import Prediction
        from sqlalchemy import func as sa_func

        # 获取所有已结束且有预测的比赛
        stats = db.query(
            Prediction.is_correct,
            sa_func.count(Prediction.id)
        ).join(
            Match, Prediction.match_id == Match.id
        ).filter(
            Match.status == MatchStatus.FINISHED,
            Match.home_score.isnot(None),
            Prediction.home_win_prob.isnot(None)
        ).group_by(Prediction.is_correct).all()

        total = sum(s[1] for s in stats)
        correct = sum(s[1] for s in stats if s[0] == True)

        return {
            "total_predictions": total,
            "correct_predictions": correct,
            "accuracy_rate": round(correct / total, 4) if total > 0 else 0,
        }

    def _calculate_accuracy_by_league(self, db: Session) -> dict:
        """按联赛统计预测准确率"""
        from app.models.prediction import Prediction
        from sqlalchemy import func as sa_func, case

        results = db.query(
            Match.league,
            sa_func.count(Prediction.id).label("total"),
            sa_func.sum(case((Prediction.is_correct == True, 1), else_=0)).label("correct")
        ).join(
            Prediction, Match.id == Prediction.match_id
        ).filter(
            Match.status == MatchStatus.FINISHED,
            Match.home_score.isnot(None)
        ).group_by(Match.league).all()

        return {
            row.league: {
                "total": row.total,
                "correct": row.correct or 0,
                "accuracy": round((row.correct or 0) / row.total, 4) if row.total > 0 else 0
            }
            for row in results
        }

    # ============================================
    # 赛果采集
    # ============================================

    async def fetch_match_results_from_api(self, target_date: date = None) -> list[dict]:
        """从竞彩赛果API获取比赛结果"""
        if target_date is None:
            target_date = date.today()

        date_str = target_date.isoformat()
        value = await self._get(API["match_result"], {
            "matchBeginDate": date_str,
            "matchEndDate": date_str,
            "leagueId": "",
            "pageSize": "100",
            "pageNo": "1",
            "isFix": "0",
            "matchPage": "1",
            "pcOrWap": "1",
        })

        if not value:
            return []

        results = []
        for m in value.get("matchResult") or []:
            # 解析比分 sectionsNo999 格式为 "1:2"
            full_score = m.get("sectionsNo999", "")
            half_score = m.get("sectionsNo1", "")

            home_score = None
            away_score = None
            if full_score and ":" in full_score:
                try:
                    home_score, away_score = map(int, full_score.split(":"))
                except (ValueError, TypeError):
                    pass

            results.append({
                "match_id": m.get("matchId"),
                "match_num": m.get("matchNumStr", ""),
                "league": m.get("leagueNameAbbr", ""),
                "home_team": m.get("homeTeam", ""),
                "away_team": m.get("awayTeam", ""),
                "home_score": home_score,
                "away_score": away_score,
                "half_score": half_score,
                "win_flag": m.get("winFlag", ""),  # H=主胜, D=平, A=客胜
                # 赔率数据
                "home_win": self._safe_float(m.get("h")),  # 主胜赔率
                "draw": self._safe_float(m.get("d")),      # 平局赔率
                "away_win": self._safe_float(m.get("a")),    # 客胜赔率
                "handicap": self._safe_float(m.get("goalLine")),  # 让球数
            })

        return results

    async def update_match_results(self, db: Session, target_date: date = None) -> dict:
        """更新比赛结果到数据库（从竞彩赛果API获取比分）"""
        start = datetime.now()
        if target_date is None:
            target_date = date.today()

        logger.info(f"开始更新比赛结果 | 日期: {target_date}")

        # 从API获取赛果
        api_results = await self.fetch_match_results_from_api(target_date)
        if not api_results:
            return {"success": True, "updated": 0, "message": f"{target_date} 暂无赛果数据"}

        logger.info(f"从API获取到 {len(api_results)} 场比赛结果")

        # 从数据库中查找目标日期的比赛
        start_datetime = datetime.combine(target_date, datetime.min.time())
        end_datetime = datetime.combine(target_date + timedelta(days=1), datetime.min.time())

        db_matches = db.query(Match).filter(
            Match.match_time >= start_datetime,
            Match.match_time < end_datetime
        ).all()

        # 创建球队名到比赛的映射
        match_map = {}
        for m in db_matches:
            if m.home_team and m.away_team:
                key = f"{m.home_team.name}_{m.away_team.name}"
                match_map[key] = m

        # 更新数据库
        updated = 0
        matched = 0
        created = 0  # 新创建的比赛数量
        accuracy_results = []
        for r in api_results:
            try:
                home_name = r["home_team"]
                away_name = r["away_team"]

                # 尝试匹配数据库中的比赛
                match = None

                # 1. 先用球队名匹配
                key = f"{home_name}_{away_name}"
                match = match_map.get(key)

                # 2. 如果没匹配到，用external_id匹配
                if not match and r.get("match_id"):
                    ext_id = f"jc_{r['match_id']}"
                    match = db.query(Match).filter(Match.external_id == ext_id).first()

                # 3. 如果仍然没匹配到，创建新比赛记录
                if not match and r["home_score"] is not None:
                    logger.info(f"数据库中未找到比赛，自动创建: {home_name} vs {away_name}")
                    
                    # 获取或创建主队
                    home_team = db.query(Team).filter(Team.name == home_name).first()
                    if not home_team:
                        home_team = Team(name=home_name)
                        db.add(home_team)
                        db.flush()  # 获取ID
                    
                    # 获取或创建客队
                    away_team = db.query(Team).filter(Team.name == away_name).first()
                    if not away_team:
                        away_team = Team(name=away_name)
                        db.add(away_team)
                        db.flush()  # 获取ID
                    
                    # 创建比赛记录（使用API返回的日期作为比赛时间）
                    match = Match(
                        league=r.get("league", "未知联赛"),
                        match_num=r.get("match_num", ""),
                        home_team_id=home_team.id,
                        away_team_id=away_team.id,
                        match_time=datetime.combine(target_date, datetime.min.time()),
                        status=MatchStatus.FINISHED,
                        external_id=f"jc_{r.get('match_id', '')}",
                    )
                    db.add(match)
                    db.flush()  # 获取ID
                    created += 1

                if match and r["home_score"] is not None:
                    match.home_score = r["home_score"]
                    match.away_score = r["away_score"]
                    match.total_goals = (r["home_score"] or 0) + (r["away_score"] or 0)
                    match.status = MatchStatus.FINISHED
                    match.updated_at = datetime.now()
                    updated += 1
                    matched += 1

                    # 保存半场比分和半全场结果
                    if r.get("half_score"):
                        match.half_score = r["half_score"]
                        # 计算半全场结果
                        match.half_full_result = self._calculate_half_full_result(r["half_score"], r.get("win_flag", ""))

                    # 同时保存赔率数据
                    if r.get("home_win") or r.get("draw") or r.get("away_win"):
                        existing_odds = db.query(Odds).filter(Odds.match_id == match.id).first()
                        if existing_odds:
                            # 更新已有赔率
                            existing_odds.home_win = r.get("home_win")
                            existing_odds.draw = r.get("draw")
                            existing_odds.away_win = r.get("away_win")
                            existing_odds.handicap = r.get("handicap")
                            existing_odds.fetched_at = datetime.now()
                        else:
                            # 创建新赔率记录
                            odds_record = Odds(
                                match_id=match.id,
                                bookmaker="竞彩官方",
                                home_win=r.get("home_win"),
                                draw=r.get("draw"),
                                away_win=r.get("away_win"),
                                handicap=r.get("handicap"),
                                fetched_at=datetime.now(),
                            )
                            db.add(odds_record)

                    # 计算预测准确性
                    acc_result = self.calculate_prediction_accuracy(db, match.id)
                    if acc_result.get("has_prediction"):
                        accuracy_results.append(acc_result)

                    logger.debug(f"更新比赛: {home_name} vs {away_name} = {r['home_score']}:{r['away_score']}")
                elif r["home_score"] is not None:
                    # 数据库中没有这场比赛，可能是新比赛
                    logger.debug(f"未找到比赛: {home_name} vs {away_name}")

            except Exception as e:
                logger.error(f"更新比赛结果失败: {e}")
                continue

        db.commit()

        # === 动态ELO更新 ===
        elo_updated = 0
        elo_errors = 0
        try:
            elo_calc = DynamicEloCalculator(db)
            season = f"{target_date.year}-{target_date.year + 1}" if target_date.month >= 8 else f"{target_date.year - 1}-{target_date.year}"

            for r in api_results:
                if r["home_score"] is not None and r["away_score"] is not None:
                    try:
                        result = elo_calc.update_elo_from_result(
                            home_team_name=r["home_team"],
                            away_team_name=r["away_team"],
                            home_score=r["home_score"],
                            away_score=r["away_score"],
                            league=r.get("league", "unknown"),
                            season=season,
                            match_date=datetime.combine(target_date, datetime.min.time())
                        )
                        if result.get("success"):
                            elo_updated += 1
                    except Exception as elo_err:
                        logger.debug(f"ELO更新跳过: {r['home_team']} vs {r['away_team']} - {elo_err}")
                        elo_errors += 1

            db.commit()
            logger.info(f"动态ELO更新完成: {elo_updated}场已更新, {elo_errors}场跳过")
        except Exception as e:
            logger.warning(f"动态ELO更新失败: {e}")

        # === 每日2串1自动结算 ===
        parlay_settled = 0
        try:
            from app.services.daily_parlay import get_daily_parlay_service
            settle_result = get_daily_parlay_service().settle_pending(db)
            parlay_settled = settle_result.get("settled_count", 0)
            if parlay_settled:
                logger.info(f"每日2串1自动结算: {parlay_settled}单已结算")
        except Exception as e:
            logger.warning(f"每日2串1自动结算失败: {e}")

        elapsed = (datetime.now() - start).total_seconds()

        # 计算整体准确率
        total_acc = self.calculate_all_accuracy(db)
        correct_count = sum(1 for r in accuracy_results if r.get("is_correct"))

        msg = f"赛果更新完成: {matched}场已存在, {created}场新创建, {updated}场比分已更新"
        if accuracy_results:
            msg += f", 本次准确率 {correct_count}/{len(accuracy_results)} = {correct_count/len(accuracy_results):.1%}"

        logger.info(f"赛果更新完成 | {elapsed:.1f}s | {msg}")

        return {
            "date": target_date.isoformat(),
            "success": True,
            "api_results": len(api_results),
            "matched": matched,
            "created": created,
            "updated": updated,
            "elo_updated": elo_updated,
            "parlay_settled": parlay_settled,
            "this_batch": {
                "total": len(accuracy_results),
                "correct": correct_count,
                "accuracy": round(correct_count / len(accuracy_results), 4) if accuracy_results else 0,
            },
            "overall_stats": {
                "total_predictions": total_acc["total_predictions"],
                "correct_predictions": total_acc["correct_predictions"],
                "overall_accuracy": total_acc["accuracy_rate"],
            },
            "message": msg,
            "elapsed_seconds": round(elapsed, 2),
        }


def auto_predict_matches(db: Session, target_date: date = None) -> dict:
    """
    自动为采集的比赛生成预测记录
    
    Args:
        db: 数据库会话
        target_date: 目标日期，默认今天
        
    Returns:
        dict: 预测生成统计
    """
    from app.models.prediction import Prediction
    from app.models.odds import Odds
    
    if target_date is None:
        target_date = date.today()
    
    stats = {"total": 0, "predicted": 0, "skipped": 0, "errors": 0}
    
    # 查询当天采集且未预测的比赛
    matches = db.query(Match).filter(
        Match.match_date == target_date.isoformat(),
        Match.status != MatchStatus.FINISHED  # 排除已结束的比赛
    ).all()
    
    stats["total"] = len(matches)
    
    for match in matches:
        try:
            # 检查是否已有预测记录
            existing = db.query(Prediction).filter(
                Prediction.match_id == match.id
            ).first()
            
            if existing:
                stats["skipped"] += 1
                continue
            
            # 使用预测引擎生成预测
            engine = PredictionEngine(league=match.league)
            result = engine.predict(match.id, db, league=match.league)
            
            if not result:
                stats["skipped"] += 1
                continue
            
            # 计算预测方向
            probs = {
                'home_win': result.home_win_prob,
                'draw': result.draw_prob,
                'away_win': result.away_win_prob,
            }
            predicted_direction = max(probs, key=probs.get)
            
            # 保存预测记录
            prediction = Prediction(
                match_id=match.id,
                model_version=MODEL_VERSION,
                home_win_prob=result.home_win_prob,
                draw_prob=result.draw_prob,
                away_win_prob=result.away_win_prob,
                predicted_home_score=result.predicted_home_score,
                predicted_away_score=result.predicted_away_score,
                over_2_5_prob=result.over_2_5_prob,
                confidence=result.confidence,
                recommendation=result.recommendation,
                predicted_direction=predicted_direction,
                ev=getattr(result, 'ev', 0) or 0,
                ev_pass=getattr(result, 'ev_pass', False) or False,
            )
            db.add(prediction)
            db.commit()
            stats["predicted"] += 1
            
        except Exception as e:
            logger.warning(f"自动预测比赛 {match.id} 失败: {e}")
            stats["errors"] += 1
            db.rollback()
    
    logger.info(f"自动预测完成: {stats['predicted']}/{stats['total']} 场生成预测, {stats['skipped']} 跳过, {stats['errors']} 错误")
    return stats
