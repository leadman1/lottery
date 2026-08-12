"""
澳客网(okooo.com)数据采集 + 参数自动校准
==========================================
从澳客网采集联赛实时统计数据，自动校准预测参数。

采集内容：
- 胜平负分布（主胜率/平局率/客胜率）
- 进球统计（场均进球/主队场均/客队场均）
- 攻击力排行（进球最多/最少球队）
- 防守排行（失球最多/最少球队）

校准逻辑：
- home_win_baseline ← 实际主胜率
- draw_baseline ← 实际平局率
- away_win_baseline ← 实际客胜率
- home_advantage ← 主队场均进球/客队场均进球 比值推算
- poisson_lambda_cap ← 场均进球 * 1.1
- poisson_home_boost ← 主队场均/总场均

支持联赛：
- K联赛1: league_id=410
- 瑞超: league_id=36
- 英超: league_id=36 (需要确认)
"""

import re
import logging
import requests
from bs4 import BeautifulSoup
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from datetime import datetime

logger = logging.getLogger(__name__)

# 是否使用playwright（澳客网有WAF，requests会被拦截返回405）
USE_PLAYWRIGHT = True

# 澳客网联赛ID映射
OKOOO_LEAGUE_MAP = {
    "K1": {"league_id": 410, "name": "K联赛1"},
    "K2": {"league_id": 411, "name": "K联赛2"},
    "SWE": {"league_id": 36, "name": "瑞典超"},
    "EPL": {"league_id": 36, "name": "英超"},  # 需要确认实际ID
    "NOR": {"league_id": 52, "name": "挪超"},
}

# 请求头（模拟浏览器）
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://www.okooo.com/",
}


@dataclass
class OkoooLeagueStats:
    """澳客网联赛统计数据"""
    league_code: str
    league_name: str
    season: str = ""
    
    # 比赛完成情况
    total_matches: int = 0
    completed_matches: int = 0
    completion_rate: float = 0.0
    
    # 胜平负统计
    home_wins: int = 0
    draws: int = 0
    away_wins: int = 0
    home_win_rate: float = 0.0
    draw_rate: float = 0.0
    away_win_rate: float = 0.0
    
    # 进球统计
    total_goals: int = 0
    avg_goals: float = 0.0
    home_goals: int = 0
    home_avg_goals: float = 0.0
    away_goals: int = 0
    away_avg_goals: float = 0.0
    
    # 攻击力排行
    best_attack_team: str = ""
    best_attack_goals: int = 0
    best_home_attack_team: str = ""
    best_home_attack_goals: int = 0
    best_away_attack_team: str = ""
    best_away_attack_goals: int = 0
    worst_attack_team: str = ""
    worst_attack_goals: int = 0
    
    # 防守排行
    best_defense_team: str = ""
    best_defense_conceded: int = 0
    worst_defense_team: str = ""
    worst_defense_conceded: int = 0
    
    # 球队列表
    teams: List[str] = field(default_factory=list)
    
    # 采集时间
    fetched_at: str = ""
    
    # 原始URL
    source_url: str = ""


def _fetch_page_content(url: str) -> Optional[str]:
    """
    获取页面HTML内容
    优先使用playwright（绕过WAF），失败则回退requests
    """
    # 方案1: Playwright无头浏览器（推荐，绕过WAF）
    if USE_PLAYWRIGHT:
        try:
            html = _fetch_with_playwright(url)
            if html and len(html) > 3000:
                return html
        except Exception as e:
            logger.warning(f"Playwright采集失败: {e}，尝试requests")
    
    # 方案2: requests直接请求（可能被WAF拦截）
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.encoding = 'gbk'
        if resp.status_code == 200 and len(resp.content) > 3000:
            return resp.text
    except Exception as e:
        logger.warning(f"requests采集失败: {e}")
    
    return None


def _fetch_with_playwright(url: str) -> Optional[str]:
    """使用Playwright无头浏览器获取页面"""
    from playwright.sync_api import sync_playwright
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
            locale="zh-CN",
        )
        page = context.new_page()
        
        try:
            page.goto(url, wait_until="networkidle", timeout=20000)
            # 等待数据加载
            page.wait_for_timeout(1500)
            html = page.content()
            return html
        except Exception as e:
            logger.error(f"Playwright页面加载失败: {e}")
            return None
        finally:
            browser.close()


def fetch_league_feature(league_code: str, season_id: Optional[str] = None) -> Optional[OkoooLeagueStats]:
    """
    从澳客网采集联赛特征数据
    
    Args:
        league_code: 联赛代码 (K1, K2, SWE等)
        season_id: 赛季ID（如110594），不传则尝试自动获取最新赛季
    
    Returns:
        OkoooLeagueStats 或 None
    """
    league_info = OKOOO_LEAGUE_MAP.get(league_code.upper())
    if not league_info:
        logger.warning(f"未找到联赛 {league_code} 的澳客网映射")
        return None
    
    league_id = league_info["league_id"]
    
    # 如果没有指定赛季ID，先获取赛季列表
    if not season_id:
        season_id = _get_latest_season_id(league_id)
        if not season_id:
            logger.error(f"无法获取联赛 {league_code} 的最新赛季ID")
            return None
    
    url = f"https://www.okooo.com/soccer/league/{league_id}/feature/{season_id}/"
    logger.info(f"采集澳客网数据: {url}")
    
    html = _fetch_page_content(url)
    if not html:
        logger.error(f"无法获取页面内容: {url}")
        return None
    
    stats = _parse_feature_page(html, league_code, league_info["name"])
    if stats:
        stats.source_url = url
        stats.fetched_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    return stats


def _get_latest_season_id(league_id: int) -> Optional[str]:
    """获取联赛最新赛季ID"""
    url = f"https://www.okooo.com/soccer/league/{league_id}/schedule/"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        resp.encoding = 'gbk'
        if resp.status_code != 200:
            return None
        
        # 从页面中提取赛季ID（通常在链接中 /schedule/110594/）
        pattern = r'/schedule/(\d+)/'
        matches = re.findall(pattern, resp.text)
        if matches:
            # 取最大的赛季ID（最新赛季）
            return max(matches, key=int)
        return None
    except Exception as e:
        logger.error(f"获取赛季ID失败: {e}")
        return None


def _parse_feature_page(html: str, league_code: str, league_name: str) -> Optional[OkoooLeagueStats]:
    """解析联赛特征页面HTML"""
    soup = BeautifulSoup(html, 'html.parser')
    stats = OkoooLeagueStats(league_code=league_code.upper(), league_name=league_name)
    
    # 提取赛季信息
    title = soup.find('title')
    if title:
        season_match = re.search(r'(\d{4})', title.get_text())
        if season_match:
            stats.season = season_match.group(1)
    
    # 方法1: 通过文本内容解析（更稳定）
    text = soup.get_text()
    
    # 解析比赛完成情况
    _parse_completion(text, stats)
    
    # 解析胜平负统计
    _parse_win_draw_loss(text, stats)
    
    # 解析进球统计
    _parse_goals(text, stats)
    
    # 解析攻击力和防守排行
    _parse_attack_defense(text, stats)
    
    # 解析球队列表
    _parse_teams(soup, stats)
    
    # 验证数据有效性
    if stats.completed_matches == 0 and stats.home_win_rate == 0:
        logger.warning("解析结果为空，可能页面结构变化")
        return None
    
    return stats


def _parse_completion(text: str, stats: OkoooLeagueStats):
    """解析比赛完成情况"""
    # 匹配: 已完成比赛 123 61.5%
    m = re.search(r'已完成比赛\s*(\d+)\s*([\d.]+)%', text)
    if m:
        stats.completed_matches = int(m.group(1))
        stats.completion_rate = float(m.group(2))
    
    # 匹配未完成
    m2 = re.search(r'未完成比赛\s*(\d+)\s*([\d.]+)%', text)
    if m2:
        uncompleted = int(m2.group(1))
        stats.total_matches = stats.completed_matches + uncompleted


def _parse_win_draw_loss(text: str, stats: OkoooLeagueStats):
    """解析胜平负统计"""
    # 主队胜场 33 26.83%
    m = re.search(r'主队胜场\s*(\d+)\s*([\d.]+)%', text)
    if m:
        stats.home_wins = int(m.group(1))
        stats.home_win_rate = float(m.group(2)) / 100
    
    # 平局 40 32.52%
    m = re.search(r'平局\s*(\d+)\s*([\d.]+)%', text)
    if m:
        stats.draws = int(m.group(1))
        stats.draw_rate = float(m.group(2)) / 100
    
    # 客队胜场 50 40.65%
    m = re.search(r'客队胜场\s*(\d+)\s*([\d.]+)%', text)
    if m:
        stats.away_wins = int(m.group(1))
        stats.away_win_rate = float(m.group(2)) / 100


def _parse_goals(text: str, stats: OkoooLeagueStats):
    """解析进球统计"""
    # 总进球数 286 场均入球 2.33
    m = re.search(r'总进球数\s*(\d+)\s*场均入球\s*([\d.]+)', text)
    if m:
        stats.total_goals = int(m.group(1))
        stats.avg_goals = float(m.group(2))
    
    # 主队进球数 132 场均入球 1.07
    m = re.search(r'主队进球数\s*(\d+)\s*场均入球\s*([\d.]+)', text)
    if m:
        stats.home_goals = int(m.group(1))
        stats.home_avg_goals = float(m.group(2))
    
    # 客队进球数 154 场均入球 1.25
    m = re.search(r'客队进球数\s*(\d+)\s*场均入球\s*([\d.]+)', text)
    if m:
        stats.away_goals = int(m.group(1))
        stats.away_avg_goals = float(m.group(2))


def _parse_attack_defense(text: str, stats: OkoooLeagueStats):
    """解析攻击力和防守排行"""
    # 攻击力最佳 首尔FC 27
    m = re.search(r'攻击力最佳\s*(.+?)\s*(\d+)', text)
    if m:
        stats.best_attack_team = m.group(1).strip()
        stats.best_attack_goals = int(m.group(2))
    
    # 主场攻击力最佳
    m = re.search(r'主场攻击力最佳\s*(.+?)\s*(\d+)', text)
    if m:
        stats.best_home_attack_team = m.group(1).strip()
        stats.best_home_attack_goals = int(m.group(2))
    
    # 客场攻击力最佳
    m = re.search(r'客场攻击力最佳\s*(.+?)\s*(\d+)', text)
    if m:
        stats.best_away_attack_team = m.group(1).strip()
        stats.best_away_attack_goals = int(m.group(2))
    
    # 攻击力最差
    m = re.search(r'攻击力最差\s*(.+?)\s*(\d+)', text)
    if m:
        stats.worst_attack_team = m.group(1).strip()
        stats.worst_attack_goals = int(m.group(2))
    
    # 防守最佳（失球最少）
    m = re.search(r'防守最佳\s*(.+?)\s*(\d+)', text)
    if m:
        stats.best_defense_team = m.group(1).strip()
        stats.best_defense_conceded = int(m.group(2))
    
    # 防守最差
    m = re.search(r'防守最差\s*(.+?)\s*(\d+)', text)
    if m:
        stats.worst_defense_team = m.group(1).strip()
        stats.worst_defense_conceded = int(m.group(2))


def _parse_teams(soup: BeautifulSoup, stats: OkoooLeagueStats):
    """解析球队列表"""
    # 球队通常在侧边栏的链接中
    team_links = soup.find_all('a', href=re.compile(r'/soccer/team/\d+/'))
    seen = set()
    for link in team_links:
        name = link.get_text().strip()
        if name and name not in seen and len(name) >= 2:
            seen.add(name)
            stats.teams.append(name)


# ============================================================
# 参数校准逻辑
# ============================================================

def calibrate_params(stats: OkoooLeagueStats) -> Dict:
    """
    根据澳客网采集数据校准预测参数
    
    校准规则：
    1. home_win_baseline = 实际主胜率
    2. draw_baseline = 实际平局率
    3. away_win_baseline = 实际客胜率
    4. home_advantage = 基于主/客进球比推算
    5. poisson_lambda_cap = 场均进球 * 1.15（留余量）
    6. poisson_home_boost = 主队场均 / 总场均 * 2
    7. draw_min/draw_max 根据实际平局率调整范围
    
    Returns:
        校准后的参数字典（可直接用于保存）
    """
    if stats.completed_matches < 10:
        logger.warning(f"样本量不足({stats.completed_matches}场)，不建议校准")
        return {}
    
    calibrated = {}
    
    # 1. 胜平负基线 ← 实际胜率
    if stats.home_win_rate > 0:
        calibrated["home_win_baseline"] = round(stats.home_win_rate, 4)
    if stats.draw_rate > 0:
        calibrated["draw_baseline"] = round(stats.draw_rate, 4)
    if stats.away_win_rate > 0:
        calibrated["away_win_baseline"] = round(stats.away_win_rate, 4)
    
    # 2. 主场优势系数 ← 主/客进球比
    if stats.home_avg_goals > 0 and stats.away_avg_goals > 0:
        # 进球比反映主场优势强度
        goal_ratio = stats.home_avg_goals / stats.away_avg_goals
        # 映射到主场优势系数: ratio=1.0 → 1.00, ratio=1.2 → 1.15
        home_adv = 1.0 + (goal_ratio - 1.0) * 0.75
        home_adv = max(1.0, min(1.25, home_adv))  # 限制范围
        calibrated["home_advantage"] = round(home_adv, 3)
    
    # 3. 泊松参数 ← 场均进球
    if stats.avg_goals > 0:
        # λ上界 = 场均进球 * 1.15（留15%余量给高进球比赛）
        lambda_cap = round(stats.avg_goals * 1.15, 2)
        lambda_cap = max(1.8, min(3.5, lambda_cap))
        calibrated["poisson_lambda_cap"] = lambda_cap
        
        # 主场λ加成 = 主队场均 / (总场均/2)
        if stats.home_avg_goals > 0:
            home_boost = stats.home_avg_goals / (stats.avg_goals / 2)
            home_boost = max(0.90, min(1.30, home_boost))
            calibrated["poisson_home_boost"] = round(home_boost, 3)
    
    # 4. 平局范围调整
    if stats.draw_rate > 0:
        draw_min = max(0.12, stats.draw_rate - 0.10)
        draw_max = min(0.50, stats.draw_rate + 0.10)
        calibrated["draw_min"] = round(draw_min, 3)
        calibrated["draw_max"] = round(draw_max, 3)
        # 平局修正δ = 实际平局率与基线的偏差
        calibrated["draw_delta"] = round(min(0.10, stats.draw_rate * 0.25), 3)
    
    # 5. 置信度门禁调整（基于数据离散度）
    if stats.home_win_rate > 0 and stats.away_win_rate > 0:
        # 如果主客胜率差距大（如英超），预测更容易，门槛可降低
        # 如果差距小（如K联赛），预测更难，门槛应提高
        win_spread = abs(stats.home_win_rate - stats.away_win_rate)
        if win_spread < 0.10:
            # 主客接近，不确定性高
            calibrated["confidence_threshold"] = 0.50
            calibrated["min_prob_diff"] = 0.10
        elif win_spread < 0.15:
            calibrated["confidence_threshold"] = 0.46
            calibrated["min_prob_diff"] = 0.09
        else:
            calibrated["confidence_threshold"] = 0.42
            calibrated["min_prob_diff"] = 0.08
    
    return calibrated


def calibrate_and_format(stats: OkoooLeagueStats) -> Dict:
    """
    采集+校准一体化，返回完整的校准报告
    
    Returns:
        {
            "success": bool,
            "stats": 采集数据摘要,
            "calibrated": 校准后参数,
            "changes": 变更说明列表,
            "sample_size": 样本量,
            "recommendation": 建议
        }
    """
    if not stats or stats.completed_matches == 0:
        return {
            "success": False,
            "error": "采集数据为空或无已完成比赛",
        }
    
    calibrated = calibrate_params(stats)
    
    if not calibrated:
        return {
            "success": False,
            "error": f"样本量不足({stats.completed_matches}场)，至少需要10场",
        }
    
    # 生成变更说明
    changes = []
    if "home_win_baseline" in calibrated:
        changes.append(f"主胜基线 → {calibrated['home_win_baseline']*100:.1f}% (实际{stats.home_win_rate*100:.1f}%)")
    if "draw_baseline" in calibrated:
        changes.append(f"平局基线 → {calibrated['draw_baseline']*100:.1f}% (实际{stats.draw_rate*100:.1f}%)")
    if "away_win_baseline" in calibrated:
        changes.append(f"客胜基线 → {calibrated['away_win_baseline']*100:.1f}% (实际{stats.away_win_rate*100:.1f}%)")
    if "home_advantage" in calibrated:
        changes.append(f"主场优势 → {calibrated['home_advantage']:.3f}")
    if "poisson_lambda_cap" in calibrated:
        changes.append(f"泊松λ上界 → {calibrated['poisson_lambda_cap']:.2f} (场均{stats.avg_goals:.2f}球)")
    if "poisson_home_boost" in calibrated:
        changes.append(f"主场λ加成 → {calibrated['poisson_home_boost']:.3f}")
    if "confidence_threshold" in calibrated:
        changes.append(f"置信度门槛 → {calibrated['confidence_threshold']*100:.0f}%")
    
    # 建议
    recommendation = ""
    if stats.completed_matches < 30:
        recommendation = f"当前仅{stats.completed_matches}场数据，建议赛季中期(50场+)再校准"
    elif stats.completed_matches < 80:
        recommendation = f"已有{stats.completed_matches}场数据，校准结果较可靠"
    else:
        recommendation = f"基于{stats.completed_matches}场数据，校准结果高度可靠"
    
    return {
        "success": True,
        "stats": {
            "league": stats.league_name,
            "season": stats.season,
            "completed": stats.completed_matches,
            "total": stats.total_matches,
            "home_win_rate": round(stats.home_win_rate * 100, 2),
            "draw_rate": round(stats.draw_rate * 100, 2),
            "away_win_rate": round(stats.away_win_rate * 100, 2),
            "avg_goals": stats.avg_goals,
            "home_avg_goals": stats.home_avg_goals,
            "away_avg_goals": stats.away_avg_goals,
            "best_attack": f"{stats.best_attack_team}({stats.best_attack_goals}球)",
            "worst_defense": f"{stats.worst_defense_team}(失{stats.worst_defense_conceded}球)",
            "teams": stats.teams,
        },
        "calibrated": calibrated,
        "changes": changes,
        "sample_size": stats.completed_matches,
        "recommendation": recommendation,
        "fetched_at": stats.fetched_at,
        "source_url": stats.source_url,
    }


# ============================================================
# 手动粘贴文本解析（用户从澳客网复制页面文本）
# ============================================================

def parse_pasted_text(text: str, league_code: str = "K1", league_name: str = "") -> Optional[OkoooLeagueStats]:
    """
    解析用户从澳客网页面复制粘贴的文本
    
    澳客网页面文本格式示例：
        已完成比赛 123 61.5%
        未完成比赛 77 38.5%
        主队胜场 33 26.83%
        平局 40 32.52%
        客队胜场 50 40.65%
        总进球数 286 场均入球 2.33
        主队进球数 132 场均入球 1.07
        客队进球数 154 场均入球 1.25
    """
    if not text or len(text.strip()) < 20:
        return None
    
    info = OKOOO_LEAGUE_MAP.get(league_code.upper(), {})
    if not league_name:
        league_name = info.get("name", league_code)
    
    stats = OkoooLeagueStats(league_code=league_code.upper(), league_name=league_name)
    
    # 复用已有的解析函数
    _parse_completion(text, stats)
    _parse_win_draw_loss(text, stats)
    _parse_goals(text, stats)
    _parse_attack_defense(text, stats)
    
    # 尝试提取赛季信息
    season_match = re.search(r'(\d{4})\s*赛季', text)
    if season_match:
        stats.season = season_match.group(1)
    
    # 尝试提取球队名
    team_patterns = [
        r'攻击力最佳\s*(.+?)\s*(\d+)',
        r'主场攻击力最佳\s*(.+?)\s*(\d+)',
        r'客场攻击力最佳\s*(.+?)\s*(\d+)',
        r'攻击力最差\s*(.+?)\s*(\d+)',
        r'防守最佳\s*(.+?)\s*(\d+)',
        r'防守最差\s*(.+?)\s*(\d+)',
    ]
    for pat in team_patterns:
        m = re.search(pat, text)
        if m:
            team = m.group(1).strip()
            if team and team not in stats.teams:
                stats.teams.append(team)
    
    stats.fetched_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    stats.source_url = "手动粘贴"
    
    # 验证是否解析到有效数据
    if stats.completed_matches == 0 and stats.home_win_rate == 0:
        return None
    
    return stats
