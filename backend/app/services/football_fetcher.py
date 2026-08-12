"""
竞彩数据抓取服务
数据源: API-Football (https://www.api-football.com/)
免费额度: 100 次请求/天

主要功能:
1. 抓取每日竞彩比赛（fixtures）
2. 抓取赔率数据（odds）
3. 自动同步球队信息
"""

import logging
from datetime import datetime, date
from typing import Optional

import httpx
from sqlalchemy.orm import Session

from app.config import settings
from app.models.team import Team, Match, MatchStatus
from app.models.odds import Odds

logger = logging.getLogger(__name__)

# API-Football 联赛 ID 映射
LEAGUE_MAP = {
    39: "英超",
    140: "西甲",
    78: "德甲",
    135: "意甲",
    61: "法甲",
    2: "欧冠",
    3: "欧联",
    848: "欧协联",
    253: "中超",
    292: "韩K联",
    98: "日职联",
}

# API-Football 比赛状态映射
STATUS_MAP = {
    "NS": MatchStatus.SCHEDULED,
    "TBD": MatchStatus.SCHEDULED,
    "LIVE": MatchStatus.LIVE,
    "HT": MatchStatus.LIVE,
    "FT": MatchStatus.FINISHED,
    "AET": MatchStatus.FINISHED,
    "PEN": MatchStatus.FINISHED,
    "PST": MatchStatus.POSTPONED,
    "CANC": MatchStatus.CANCELLED,
    "SUSP": MatchStatus.POSTPONED,
    "INT": MatchStatus.POSTPONED,
}


class FootballDataFetcher:
    """竞彩数据抓取器"""

    def __init__(self):
        self.base_url = settings.FOOTBALL_API_URL
        self.api_key = settings.FOOTBALL_API_KEY
        self.headers = {
            "x-apisports-key": self.api_key or "",
        }

    async def _request(self, endpoint: str, params: dict = None) -> dict:
        """发送 API 请求"""
        url = f"{self.base_url}/{endpoint}"
        async with httpx.AsyncClient(timeout=30) as client:
            try:
                response = await client.get(url, headers=self.headers, params=params)
                response.raise_for_status()
                data = response.json()
                if data.get("errors"):
                    logger.error(f"API 返回错误: {data['errors']}")
                    return {}
                return data
            except httpx.HTTPError as e:
                logger.error(f"API 请求失败 [{endpoint}]: {e}")
                return {}

    async def _get_remaining_requests(self) -> int:
        """获取今日剩余请求次数"""
        data = await self._request("status")
        if data and "response" in data:
            return data["response"].get("requests", {}).get("limit_day", 0)
        return 0

    async def fetch_fixtures_by_date(self, date_str: str, league_ids: str = None) -> list:
        """
        按日期抓取比赛
        :param date_str: 日期字符串，格式 YYYY-MM-DD
        :param league_ids: 联赛ID列表，逗号分隔
        :return: 比赛列表
        """
        params = {"date": date_str}
        if league_ids:
            params["league"] = league_ids

        data = await self._request("fixtures", params)
        if not data or "response" not in data:
            return []

        fixtures = data["response"]
        logger.info(f"[{date_str}] 抓取到 {len(fixtures)} 场比赛")
        return fixtures

    async def fetch_fixtures_by_league(self, league_id: int, season: int, date_str: str) -> list:
        """
        按联赛+日期抓取比赛
        :param league_id: 联赛ID
        :param season: 赛季年份
        :param date_str: 日期
        :return: 比赛列表
        """
        params = {
            "league": league_id,
            "season": season,
            "from": date_str,
            "to": date_str,
        }
        data = await self._request("fixtures", params)
        if not data or "response" not in data:
            return []
        return data["response"]

    async def fetch_odds(self, fixture_id: int) -> list:
        """
        抓取比赛赔率
        :param fixture_id: 比赛ID（API-Football 的 fixture id）
        :return: 赔率列表
        """
        params = {"fixture": fixture_id}
        data = await self._request("odds", params)
        if not data or "response" not in data:
            return []
        return data["response"]

    async def fetch_odds_by_date(self, date_str: str) -> list:
        """
        按日期抓取赔率（需要付费套餐）
        :param date_str: 日期
        :return: 赔率列表
        """
        params = {"date": date_str}
        data = await self._request("odds", params)
        if not data or "response" not in data:
            return []
        return data["response"]

    def _parse_fixture(self, fixture_data: dict) -> dict:
        """解析 API-Football 比赛数据"""
        fixture = fixture_data.get("fixture", {})
        league = fixture_data.get("league", {})
        teams = fixture_data.get("teams", {})
        goals = fixture_data.get("goals", {})

        return {
            "external_id": str(fixture.get("id", "")),
            "league_name": LEAGUE_MAP.get(league.get("id"), league.get("name", "未知联赛")),
            "league_id": league.get("id"),
            "season": str(league.get("season", "")),
            "round": str(fixture.get("fixture", {}).get("round", "")),
            "match_time": fixture.get("date", ""),
            "venue": fixture.get("venue", {}).get("name", ""),
            "status": STATUS_MAP.get(fixture.get("status", {}).get("short", "NS"), MatchStatus.SCHEDULED),
            "home_team": {
                "external_id": str(teams.get("home", {}).get("id", "")),
                "name": teams.get("home", {}).get("name", ""),
                "logo": teams.get("home", {}).get("logo", ""),
            },
            "away_team": {
                "external_id": str(teams.get("away", {}).get("id", "")),
                "name": teams.get("away", {}).get("name", ""),
                "logo": teams.get("away", {}).get("logo", ""),
            },
            "home_score": goals.get("home"),
            "away_score": goals.get("away"),
        }

    def _parse_odds(self, odds_data: dict) -> list:
        """解析 API-Football 赔率数据"""
        parsed = []
        bookmakers = odds_data.get("bookmakers", [])
        for bk in bookmakers:
            bk_name = bk.get("name", "未知")
            for bet in bk.get("bets", []):
                bet_name = bet.get("name", "")
                values = bet.get("values", [])

                if bet_name == "Match Winner":
                    odds_entry = {"bookmaker": bk_name, "type": "1x2"}
                    for v in values:
                        if v["value"] == "Home":
                            odds_entry["home_win"] = float(v["odd"])
                        elif v["value"] == "Draw":
                            odds_entry["draw"] = float(v["odd"])
                        elif v["value"] == "Away":
                            odds_entry["away_win"] = float(v["odd"])
                    parsed.append(odds_entry)

                elif bet_name == "Over/Under":
                    for v in values:
                        if v.get("value") == "Over 2.5":
                            parsed.append({
                                "bookmaker": bk_name,
                                "type": "over_under",
                                "over_2_5": float(v["odd"]),
                            })
                        elif v.get("value") == "Under 2.5":
                            parsed.append({
                                "bookmaker": bk_name,
                                "type": "over_under",
                                "under_2_5": float(v["odd"]),
                            })
        return parsed

    def _sync_team(self, db: Session, team_data: dict, league_name: str) -> Team:
        """同步球队到数据库（存在则更新，不存在则创建）"""
        external_id = team_data["external_id"]

        # 尝试通过 external_id 关联查找（存储在 short_name 字段做临时标记）
        team = db.query(Team).filter(Team.name == team_data["name"]).first()

        if team:
            # 更新已有球队
            if team_data.get("logo"):
                team.logo_url = team_data["logo"]
        else:
            # 创建新球队
            team = Team(
                name=team_data["name"],
                short_name=external_id,
                logo_url=team_data.get("logo", ""),
                league=league_name,
                elo_rating=1500.0,
            )
            db.add(team)
            logger.info(f"新增球队: {team_data['name']} ({league_name})")

        db.flush()
        return team

    def _sync_match(self, db: Session, parsed: dict, home_team: Team, away_team: Team) -> Match:
        """同步比赛到数据库"""
        external_id = parsed["external_id"]

        # 检查是否已存在
        match = db.query(Match).filter(Match.external_id == external_id).first()

        if match:
            # 更新已有比赛（比分、状态可能变化）
            match.home_score = parsed.get("home_score")
            match.away_score = parsed.get("away_score")
            match.status = parsed["status"]
            logger.info(f"更新比赛: {home_team.name} vs {away_team.name} [{parsed['status'].value}]")
        else:
            match = Match(
                league=parsed["league_name"],
                season=parsed.get("season", ""),
                round=parsed.get("round", ""),
                home_team_id=home_team.id,
                away_team_id=away_team.id,
                match_time=datetime.fromisoformat(parsed["match_time"].replace("Z", "+00:00")),
                venue=parsed.get("venue", ""),
                status=parsed["status"],
                home_score=parsed.get("home_score"),
                away_score=parsed.get("away_score"),
                external_id=external_id,
            )
            db.add(match)
            logger.info(f"新增比赛: {home_team.name} vs {away_team.name} @ {parsed['match_time']}")

        db.flush()
        return match

    def _sync_odds(self, db: Session, match: Match, odds_list: list):
        """同步赔率到数据库"""
        # 合并 1x2 和 over/under 赔率
        merged = {}
        for entry in odds_list:
            bk = entry["bookmaker"]
            if bk not in merged:
                merged[bk] = {}
            merged[bk].update(entry)

        for bk_name, data in merged.items():
            if "home_win" not in data:
                continue  # 跳过不完整赔率

            # 检查是否已存在该博彩公司的赔率
            existing = db.query(Odds).filter(
                Odds.match_id == match.id,
                Odds.bookmaker == bk_name,
            ).first()

            if existing:
                existing.home_win = data.get("home_win", existing.home_win)
                existing.draw = data.get("draw", existing.draw)
                existing.away_win = data.get("away_win", existing.away_win)
                existing.over_2_5 = data.get("over_2_5", existing.over_2_5)
                existing.under_2_5 = data.get("under_2_5", existing.under_2_5)
            else:
                odds = Odds(
                    match_id=match.id,
                    bookmaker=bk_name,
                    home_win=data.get("home_win", 0),
                    draw=data.get("draw", 0),
                    away_win=data.get("away_win", 0),
                    over_2_5=data.get("over_2_5"),
                    under_2_5=data.get("under_2_5"),
                )
                db.add(odds)

        db.flush()

    async def fetch_daily_jingcai(self, db: Session, target_date: date = None) -> dict:
        """
        抓取每日竞彩数据（核心方法）
        :param db: 数据库会话
        :param target_date: 目标日期，默认今天
        :return: 抓取结果摘要
        """
        if not self.api_key:
            logger.warning("未配置 FOOTBALL_API_KEY，使用模拟数据")
            return self._fetch_mock_data(db, target_date)

        if target_date is None:
            target_date = date.today()

        date_str = target_date.isoformat()
        league_ids = settings.FETCH_LEAGUES

        logger.info(f"========== 开始抓取 {date_str} 竞彩数据 ==========")

        # 1. 抓取比赛
        fixtures = await self.fetch_fixtures_by_date(date_str, league_ids)
        if not fixtures:
            logger.info(f"[{date_str}] 没有找到比赛")
            return {"date": date_str, "matches": 0, "odds": 0, "message": "当日无比赛"}

        new_matches = 0
        updated_matches = 0
        total_odds = 0

        for fixture_data in fixtures:
            parsed = self._parse_fixture(fixture_data)

            # 2. 同步球队
            home_team = self._sync_team(db, parsed["home_team"], parsed["league_name"])
            away_team = self._sync_team(db, parsed["away_team"], parsed["league_name"])

            # 3. 同步比赛
            is_new = not db.query(Match).filter(Match.external_id == parsed["external_id"]).first()
            match = self._sync_match(db, parsed, home_team, away_team)

            if is_new:
                new_matches += 1
            else:
                updated_matches += 1

            # 4. 抓取并同步赔率
            odds_data = await self.fetch_odds(int(parsed["external_id"]))
            if odds_data:
                for odds_entry in odds_data:
                    parsed_odds = self._parse_odds(odds_entry)
                    self._sync_odds(db, match, parsed_odds)
                    total_odds += 1

        db.commit()

        result = {
            "date": date_str,
            "total_fixtures": len(fixtures),
            "new_matches": new_matches,
            "updated_matches": updated_matches,
            "odds_count": total_odds,
            "message": f"抓取完成: {len(fixtures)} 场比赛, {total_odds} 条赔率",
        }

        logger.info(f"========== 抓取完成: {result['message']} ==========")
        return result

    def _fetch_mock_data(self, db: Session, target_date: date = None) -> dict:
        """
        无 API Key 时生成模拟数据（方便开发调试）
        """
        if target_date is None:
            target_date = date.today()

        mock_teams = [
            {"name": "曼联", "league": "英超", "logo": ""},
            {"name": "利物浦", "league": "英超", "logo": ""},
            {"name": "皇马", "league": "西甲", "logo": ""},
            {"name": "巴萨", "league": "西甲", "logo": ""},
            {"name": "拜仁", "league": "德甲", "logo": ""},
            {"name": "多特", "league": "德甲", "logo": ""},
        ]

        mock_matches = [
            {"home": "曼联", "away": "利物浦", "league": "英超", "time": "20:00"},
            {"home": "皇马", "away": "巴萨", "league": "西甲", "time": "22:00"},
            {"home": "拜仁", "away": "多特", "league": "德甲", "time": "21:30"},
        ]

        created = 0
        for m in mock_matches:
            # 确保球队存在
            home_team = db.query(Team).filter(Team.name == m["home"]).first()
            if not home_team:
                home_team = Team(name=m["home"], league=m["league"], elo_rating=1700.0)
                db.add(home_team)
                db.flush()

            away_team = db.query(Team).filter(Team.name == m["away"]).first()
            if not away_team:
                away_team = Team(name=m["away"], league=m["league"], elo_rating=1700.0)
                db.add(away_team)
                db.flush()

            # 检查是否已存在
            match_time = datetime.combine(target_date, datetime.strptime(m["time"], "%H:%M").time())
            existing = db.query(Match).filter(
                Match.home_team_id == home_team.id,
                Match.away_team_id == away_team.id,
                Match.match_time == match_time,
            ).first()

            if not existing:
                match = Match(
                    league=m["league"],
                    season="2025-2026",
                    home_team_id=home_team.id,
                    away_team_id=away_team.id,
                    match_time=match_time,
                    status=MatchStatus.SCHEDULED,
                    external_id=f"mock_{m['home']}_{m['away']}_{target_date}",
                )
                db.add(match)
                db.flush()

                # 添加模拟赔率
                odds = Odds(
                    match_id=match.id,
                    bookmaker="模拟赔率",
                    home_win=2.10,
                    draw=3.40,
                    away_win=3.20,
                    over_2_5=1.85,
                    under_2_5=1.95,
                )
                db.add(odds)
                created += 1

        db.commit()

        return {
            "date": target_date.isoformat(),
            "total_fixtures": len(mock_matches),
            "new_matches": created,
            "updated_matches": 0,
            "odds_count": created,
            "message": f"[模拟模式] 生成 {created} 场模拟比赛",
            "mock": True,
        }


# 全局实例
fetcher = FootballDataFetcher()
