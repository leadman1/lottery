"""
历史规律预测源（第四预测源）
============================
利用 database/ 目录下各联赛历史数据库，量化历史规律为胜平负概率：

三级取样策略：
1. 赔率区间规律（核心）：按当场比赛欧赔（主队赔率±0.15分桶）检索历史同区间比赛，
   统计实际胜平负分布，样本数 >= 30 才采用
2. 球队样本修正（可选增强）：主/客队在历史库同赔率区间的记录（样本>=5）加权微调
3. 联赛基线兜底：样本不足时退化为该联赛近3个赛季的胜平负分布；
   联赛库不存在或总样本 < 20 时返回 None（不启用第四源）

输出: {"home": p, "draw": p, "away": p, "sample_count": n, "source": "odds_range|league_baseline"}
"""

import os
import glob
import sqlite3
import logging
import time
from typing import Optional, List, Dict

logger = logging.getLogger(__name__)

# 历史数据库根目录: backend/app/services/../../.. = 项目根目录
HISTORY_DB_DIR = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..", "database")
)

# 竞彩联赛名称关键词 → 历史库文件夹名
LEAGUE_FOLDER_ALIASES = {
    "K联赛": ["K联赛", "K1", "K2", "韩K", "韩职联"],
    "英超": ["英超"],
    "英冠": ["英冠"],
    "德甲": ["德甲"],
    "德乙": ["德乙"],
    "意甲": ["意甲"],
    "西甲": ["西甲"],
    "法乙": ["法乙"],
    "荷甲": ["荷甲"],
    "荷乙": ["荷乙"],
    "葡超": ["葡超"],
    "苏超": ["苏超"],
    "挪超": ["挪超"],
    "瑞超历史数据": ["瑞超"],
    "芬超": ["芬超"],
    "欧冠": ["欧冠"],
    "欧联杯": ["欧联"],
}

# 取样阈值
ODDS_RANGE_MIN_SAMPLES = 30    # 赔率区间最少样本
TEAM_MIN_SAMPLES = 5           # 球队修正最少样本
LEAGUE_BASELINE_MIN_SAMPLES = 20  # 联赛基线最少样本
ODDS_BUCKET = 0.15             # 赔率分桶半径

# 缓存（避免预测多场比赛时重复查库）
_cache: Dict[str, dict] = {}
_CACHE_TTL = 600  # 10分钟


def _cache_get(key: str):
    entry = _cache.get(key)
    if entry and time.time() - entry["ts"] < _CACHE_TTL:
        return entry["data"]
    return None


def _cache_set(key: str, data):
    _cache[key] = {"ts": time.time(), "data": data}


def _validate_db(db_path: str) -> bool:
    """验证数据库是否含历史规律模块必需的表和字段"""
    try:
        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='matches'")
        if not c.fetchone():
            conn.close()
            return False
        c.execute("PRAGMA table_info(matches)")
        cols = {row[1] for row in c.fetchall()}
        conn.close()
        required = {"score_home", "score_away", "season", "match_date", "home_team", "away_team"}
        return required.issubset(cols)
    except Exception:
        return False


def scan_history_dbs() -> Dict[str, str]:
    """扫描 database 目录下所有有效联赛历史库 {文件夹名: db路径}（带缓存）"""
    cached = _cache_get("__scan__")
    if cached is not None:
        return cached

    result = {}
    if os.path.isdir(HISTORY_DB_DIR):
        for folder in os.listdir(HISTORY_DB_DIR):
            folder_path = os.path.join(HISTORY_DB_DIR, folder)
            if not os.path.isdir(folder_path):
                continue
            for db_file in glob.glob(os.path.join(folder_path, "*.db")):
                if _validate_db(db_file):
                    result[folder] = db_file
                    break  # 取第一个有效的.db文件
    _cache_set("__scan__", result)
    return result


def find_history_db(league: str) -> Optional[str]:
    """根据竞彩联赛名查找对应的历史数据库路径"""
    if not league:
        return None
    dbs = scan_history_dbs()
    if not dbs:
        return None

    # 1. 别名表匹配
    for folder, keywords in LEAGUE_FOLDER_ALIASES.items():
        if any(kw.upper() in league.upper() or kw in league for kw in keywords):
            if folder in dbs:
                return dbs[folder]

    # 2. 通用模糊匹配（去掉"历史数据"等后缀）
    for folder, db_path in dbs.items():
        base_name = folder.replace("历史数据", "").replace("数据库", "").strip()
        if base_name and (base_name in league or league in folder):
            return db_path
    return None


def _count_results(rows: List[tuple]) -> dict:
    """统计 (score_home, score_away) 行列表的胜平负分布并归一化"""
    home_wins = draws = away_wins = 0
    for sh, sa in rows:
        if sh is None or sa is None:
            continue
        if sh > sa:
            home_wins += 1
        elif sh < sa:
            away_wins += 1
        else:
            draws += 1
    total = home_wins + draws + away_wins
    if total == 0:
        return None
    return {
        "home": home_wins / total,
        "draw": draws / total,
        "away": away_wins / total,
        "sample_count": total,
    }


def _get_league_baseline(db_path: str) -> Optional[dict]:
    """联赛基线：近3个赛季的胜平负分布（带缓存）"""
    key = f"baseline::{db_path}"
    cached = _cache_get(key)
    if cached is not None:
        return cached

    try:
        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        c.execute(
            "SELECT DISTINCT season FROM matches WHERE score_home IS NOT NULL "
            "AND season IS NOT NULL ORDER BY season DESC LIMIT 3"
        )
        seasons = [r[0] for r in c.fetchall()]
        if seasons:
            placeholders = ",".join(["?"] * len(seasons))
            c.execute(
                f"SELECT score_home, score_away FROM matches "
                f"WHERE score_home IS NOT NULL AND season IN ({placeholders})",
                seasons,
            )
        else:
            c.execute("SELECT score_home, score_away FROM matches WHERE score_home IS NOT NULL")
        rows = c.fetchall()
        conn.close()
    except Exception as e:
        logger.warning(f"历史规律基线查询失败 {db_path}: {e}")
        return None

    dist = _count_results(rows)
    if not dist or dist["sample_count"] < LEAGUE_BASELINE_MIN_SAMPLES:
        _cache_set(key, None)
        return None
    _cache_set(key, dist)
    return dist


def _query_odds_range_rows(
    db_path: str,
    odds_col: str,
    odds_value: float,
    team_col: Optional[str] = None,
    team_names: Optional[List[str]] = None,
) -> List[tuple]:
    """查询赔率区间内的比赛比分记录"""
    lo, hi = odds_value - ODDS_BUCKET, odds_value + ODDS_BUCKET
    sql = (
        f"SELECT score_home, score_away FROM matches "
        f"WHERE score_home IS NOT NULL AND {odds_col} IS NOT NULL "
        f"AND {odds_col} >= ? AND {odds_col} <= ?"
    )
    params: list = [lo, hi]
    if team_col and team_names:
        placeholders = " OR ".join([f"{team_col} LIKE ?"] * len(team_names))
        sql += f" AND ({placeholders})"
        params.extend([f"%{n}%" for n in team_names])
    try:
        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        c.execute(sql, params)
        rows = c.fetchall()
        conn.close()
        return rows
    except Exception as e:
        logger.warning(f"历史规律赔率区间查询失败 {db_path}: {e}")
        return []


def _team_name_variants(cn_name: str) -> List[str]:
    """球队名变体：中文名 + 英文名（历史库可能存英文）"""
    variants = {cn_name}
    try:
        from app.routers.team_names import get_team_name_en
        en = get_team_name_en(cn_name)
        if en:
            variants.add(en)
    except Exception:
        pass
    return [v for v in variants if v]


def _normalize(dist: dict) -> dict:
    """归一化概率字典"""
    total = dist["home"] + dist["draw"] + dist["away"]
    if total <= 0:
        return {"home": 1 / 3, "draw": 1 / 3, "away": 1 / 3}
    return {k: dist[k] / total for k in ("home", "draw", "away")}


def get_match_pattern(
    league: str,
    home_team: str,
    away_team: str,
    odds_home: Optional[float] = None,
    odds_draw: Optional[float] = None,
    odds_away: Optional[float] = None,
) -> Optional[dict]:
    """
    计算单场比赛的历史规律概率（第四预测源）

    Args:
        league: 竞彩联赛名称（如"英超"、"挪超"）
        home_team/away_team: 球队中文名
        odds_home/draw/away: 当前欧赔

    Returns:
        {"home": p, "draw": p, "away": p, "sample_count": n, "source": str}
        无可用历史数据时返回 None
    """
    db_path = find_history_db(league)
    if not db_path:
        return None

    # ============ 第一级：赔率区间规律 ============
    if odds_home:
        rows = _query_odds_range_rows(db_path, "odd_home", odds_home)
        range_dist = _count_results(rows)

        if range_dist and range_dist["sample_count"] >= ODDS_RANGE_MIN_SAMPLES:
            base = {k: range_dist[k] for k in ("home", "draw", "away")}
            sample_count = range_dist["sample_count"]
            weights = {"range": 1.0, "home_team": 0.0, "away_team": 0.0}

            # ============ 第二级：球队样本修正 ============
            home_dist = None
            away_dist = None
            if home_team:
                h_rows = _query_odds_range_rows(
                    db_path, "odd_home", odds_home,
                    team_col="home_team", team_names=_team_name_variants(home_team),
                )
                hd = _count_results(h_rows)
                if hd and hd["sample_count"] >= TEAM_MIN_SAMPLES:
                    home_dist = hd
            if away_team and odds_away:
                a_rows = _query_odds_range_rows(
                    db_path, "odd_away", odds_away,
                    team_col="away_team", team_names=_team_name_variants(away_team),
                )
                ad = _count_results(a_rows)
                if ad and ad["sample_count"] >= TEAM_MIN_SAMPLES:
                    away_dist = ad

            if home_dist and away_dist:
                weights = {"range": 0.6, "home_team": 0.2, "away_team": 0.2}
            elif home_dist:
                weights = {"range": 0.75, "home_team": 0.25, "away_team": 0.0}
            elif away_dist:
                weights = {"range": 0.75, "home_team": 0.0, "away_team": 0.25}

            blended = {"home": 0.0, "draw": 0.0, "away": 0.0}
            for k in ("home", "draw", "away"):
                blended[k] += base[k] * weights["range"]
                if home_dist:
                    blended[k] += home_dist[k] * weights["home_team"]
                if away_dist:
                    blended[k] += away_dist[k] * weights["away_team"]

            result = _normalize(blended)
            result["sample_count"] = sample_count
            result["source"] = "odds_range"
            if home_dist or away_dist:
                result["source"] += "+team"
            return result

    # ============ 第三级：联赛基线兜底 ============
    baseline = _get_league_baseline(db_path)
    if baseline:
        result = _normalize(baseline)
        result["sample_count"] = baseline["sample_count"]
        result["source"] = "league_baseline"
        return result

    return None
