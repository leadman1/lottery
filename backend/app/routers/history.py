"""历史数据规律分析路由 - 使用主数据库分表"""
import sqlite3
import os
from typing import Optional
from fastapi import APIRouter, Query

router = APIRouter(prefix="/history", tags=["历史规律分析"])

# 主数据库路径
APP_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAIN_DB_PATH = os.path.join(APP_ROOT, 'football_prediction_v2.db')

# 联赛配置
LEAGUE_TABLE_MAP = {
    'K1': 'history_kleague',
    'K2': 'history_kleague2',
    'KLEAGUE': 'history_kleague',
    'EPL': 'history_epl',
    'LALIGA': 'history_laliga',
    'BUNDESLIGA': 'history_bundesliga',
    'SERIEA': 'history_seriea',
    'LIGUE1': 'history_ligue1',
    'LIGUE2': 'history_ligue2',
    'EREDIVISIE': 'history_eredivisie',
    'EREDIVISIE2': 'history_eredivisie2',
    'CHAMPIONSHIP': 'history_championship',
    'SCO': 'history_sco',
    'NOR': 'history_nor',
    'SWE': 'history_swe',
    'PRIMERA': 'history_primera',
    'UCL': 'history_ucl',
    'UEL': 'history_uel',
    'J1': 'history_j1',
    'J2': 'history_j2',
    'BUNDESLIGA2': 'history_g2',
    'G2': 'history_g2',
}

# 联赛中文名
LEAGUE_NAMES = {
    'K1': 'K联赛',
    'K2': 'K2联赛',
    'KLEAGUE': 'K联赛',
    'EPL': '英超',
    'LALIGA': '西甲',
    'BUNDESLIGA': '德甲',
    'SERIEA': '意甲',
    'LIGUE1': '法甲',
    'LIGUE2': '法乙',
    'EREDIVISIE': '荷甲',
    'EREDIVISIE2': '荷乙',
    'CHAMPIONSHIP': '英冠',
    'SCO': '苏超',
    'NOR': '挪超',
    'SWE': '瑞超',
    'PRIMERA': '葡超',
    'UCL': '欧冠',
    'UEL': '欧联',
    'J1': 'J联赛',
    'J2': 'J2联赛',
    'BUNDESLIGA2': '德乙',
    'G2': '德乙',
}


def get_db():
    """获取数据库连接"""
    conn = sqlite3.connect(MAIN_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_table_name(league_code: str) -> Optional[str]:
    """获取联赛对应的表名"""
    return LEAGUE_TABLE_MAP.get(league_code.upper())


@router.get("/leagues")
def get_leagues():
    """获取所有可用联赛"""
    leagues = []
    conn = get_db()
    c = conn.cursor()
    
    for league_code, table_name in LEAGUE_TABLE_MAP.items():
        try:
            c.execute(f'SELECT COUNT(*) as cnt FROM {table_name}')
            total = c.fetchone()[0]
            if total > 0:
                leagues.append({
                    "id": league_code,
                    "name": LEAGUE_NAMES.get(league_code, league_code),
                    "total_matches": total,
                })
        except:
            pass
    
    conn.close()
    
    return {
        "code": 0,
        "data": {
            "leagues": leagues
        }
    }


@router.get("/filters")
def get_filters(league: str = Query(..., description="联赛代码")):
    """获取联赛的筛选条件"""
    table_name = get_table_name(league)
    if not table_name:
        return {"code": 404, "message": "联赛不存在"}
    
    conn = get_db()
    c = conn.cursor()
    
    # 赛季列表
    c.execute(f'''
        SELECT DISTINCT season FROM {table_name} 
        WHERE season IS NOT NULL ORDER BY season DESC
    ''')
    seasons = [str(r[0]) for r in c.fetchall()]
    
    # 球队列表
    c.execute(f'''
        SELECT DISTINCT home_team FROM {table_name} 
        WHERE home_team IS NOT NULL
        UNION
        SELECT DISTINCT away_team FROM {table_name} 
        WHERE away_team IS NOT NULL
        ORDER BY home_team
    ''')
    teams = [r[0] for r in c.fetchall()]
    
    conn.close()
    
    return {
        "code": 0,
        "data": {
            "seasons": seasons,
            "teams": teams,
        }
    }


@router.get("/stats")
def get_stats(league: str = Query(...), seasons: Optional[str] = None):
    """获取联赛统计数据"""
    table_name = get_table_name(league)
    if not table_name:
        return {"code": 404, "message": "联赛不存在"}
    
    conn = get_db()
    c = conn.cursor()
    
    where = "WHERE home_score IS NOT NULL"
    params = []
    
    if seasons:
        season_list = [s.strip() for s in seasons.split(",")]
        placeholders = ",".join(["?"] * len(season_list))
        where += f" AND season IN ({placeholders})"
        params.extend(season_list)
    
    c.execute(f'''
        SELECT 
            COUNT(*) as total,
            SUM(CASE WHEN home_score > away_score THEN 1 ELSE 0 END) as home_wins,
            SUM(CASE WHEN home_score = away_score THEN 1 ELSE 0 END) as draws,
            SUM(CASE WHEN home_score < away_score THEN 1 ELSE 0 END) as away_wins,
            AVG(home_score) as avg_home,
            AVG(away_score) as avg_away
        FROM {table_name} {where}
    ''', params)
    
    row = c.fetchone()
    total = row['total'] or 0
    
    conn.close()
    
    return {
        "code": 0,
        "data": {
            "total_matches": total,
            "home_win_rate": round((row['home_wins'] or 0) / total * 100, 1) if total > 0 else 0,
            "draw_rate": round((row['draws'] or 0) / total * 100, 1) if total > 0 else 0,
            "away_win_rate": round((row['away_wins'] or 0) / total * 100, 1) if total > 0 else 0,
            "avg_home_goals": round(row['avg_home'], 2) if row['avg_home'] else 0,
            "avg_away_goals": round(row['avg_away'], 2) if row['avg_away'] else 0,
        }
    }


@router.get("/matches")
def get_matches(
    league: str = Query(...),
    seasons: Optional[str] = None,
    home_team: Optional[str] = None,
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=500),
):
    """获取历史比赛列表"""
    table_name = get_table_name(league)
    if not table_name:
        return {"code": 404, "message": "联赛不存在"}
    
    # 获取league_code（统一处理）
    league_code_map = {
        'history_kleague': 'K1',
        'history_kleague2': 'K2',
        'history_j1': 'J1',
        'history_j2': 'J2',
        'history_g2': 'G2',
    }
    league_code = league_code_map.get(table_name, league.upper())
    
    conn = get_db()
    c = conn.cursor()
    
    where = "WHERE home_score IS NOT NULL"
    params = []
    
    if seasons:
        season_list = [s.strip() for s in seasons.split(",")]
        placeholders = ",".join(["?"] * len(season_list))
        where += f" AND season IN ({placeholders})"
        params.extend(season_list)
    
    if home_team:
        where += " AND (home_team LIKE ? OR away_team LIKE ?)"
        params.extend([f"%{home_team}%", f"%{home_team}%"])
    
    # 总数
    c.execute(f'SELECT COUNT(*) FROM {table_name} {where}', params)
    total = c.fetchone()[0]
    
    # 数据
    offset = (page - 1) * size
    c.execute(f'''
        SELECT * FROM {table_name} {where}
        ORDER BY match_date DESC, id DESC
        LIMIT ? OFFSET ?
    ''', params + [size, offset])
    
    rows = c.fetchall()
    
    # 批量获取ELO数据
    matches_data = []
    for row in rows:
        match_id = row['id']
        season = row['season']
        home = row['home_team']
        away = row['away_team']
        
        # 从team_elo_round获取ELO
        home_elo = None
        away_elo = None
        
        # 获取比赛当场的ELO（比赛开始时的ELO = 上一轮结束后的ELO）
        # 先尝试用match_date查询同一场比赛的ELO
        try:
            c.execute('''
                SELECT elo FROM team_elo_round 
                WHERE league_code=? AND season=? AND team_name=? AND match_date=?
                LIMIT 1
            ''', (league_code, season, home, row['match_date']))
            r = c.fetchone()
            if r:
                home_elo = r[0]
            else:
                # 如果没有，尝试用round_number获取上一轮的ELO
                c.execute('''
                    SELECT elo FROM team_elo_round 
                    WHERE league_code=? AND season=? AND team_name=? AND round_number<
                    ORDER BY round_number DESC LIMIT 1
                ''', (league_code, season, home, row['round_number']))
                r = c.fetchone()
                if r:
                    home_elo = r[0]
            
            c.execute('''
                SELECT elo FROM team_elo_round 
                WHERE league_code=? AND season=? AND team_name=? AND match_date=?
                LIMIT 1
            ''', (league_code, season, away, row['match_date']))
            r = c.fetchone()
            if r:
                away_elo = r[0]
            else:
                c.execute('''
                    SELECT elo FROM team_elo_round 
                    WHERE league_code=? AND season=? AND team_name=? AND round_number<
                    ORDER BY round_number DESC LIMIT 1
                ''', (league_code, season, away, row['round_number']))
                r = c.fetchone()
                if r:
                    away_elo = r[0]
        except:
            pass
        
        elo_diff = None
        if home_elo is not None and away_elo is not None:
            elo_diff = home_elo - away_elo
        
        matches_data.append({
            "id": match_id,
            "season": season,
            "round": row['round_number'],
            "match_date": row['match_date'],
            "home_team": home,
            "away_team": away,
            "home_score": row['home_score'],
            "away_score": row['away_score'],
            "result": row['result'] if 'result' in row.keys() else None,
            "half_score": row['half_score'] if 'half_score' in row.keys() else None,
            "home_elo_before": home_elo,
            "away_elo_before": away_elo,
            "elo_diff": elo_diff,
            # 亚盘数据
            "ah_initial_handicap": row['ah_initial_handicap'] if 'ah_initial_handicap' in row.keys() else None,
            "ah_initial_home_odds": row['ah_initial_home_odds'] if 'ah_initial_home_odds' in row.keys() else None,
            "ah_initial_away_odds": row['ah_initial_away_odds'] if 'ah_initial_away_odds' in row.keys() else None,
            "ah_final_handicap": row['ah_final_handicap'] if 'ah_final_handicap' in row.keys() else None,
            "ah_final_home_odds": row['ah_final_home_odds'] if 'ah_final_home_odds' in row.keys() else None,
            "ah_final_away_odds": row['ah_final_away_odds'] if 'ah_final_away_odds' in row.keys() else None,
            # 欧赔数据
            "euro_company": row['euro_company'] if 'euro_company' in row.keys() else None,
            "euro_initial_home": row['euro_initial_home'] if 'euro_initial_home' in row.keys() else None,
            "euro_initial_draw": row['euro_initial_draw'] if 'euro_initial_draw' in row.keys() else None,
            "euro_initial_away": row['euro_initial_away'] if 'euro_initial_away' in row.keys() else None,
            "euro_final_home": row['euro_final_home'] if 'euro_final_home' in row.keys() else None,
            "euro_final_draw": row['euro_final_draw'] if 'euro_final_draw' in row.keys() else None,
            "euro_final_away": row['euro_final_away'] if 'euro_final_away' in row.keys() else None,
        })
    
    conn.close()
    
    return {
        "code": 0,
        "data": {
            "matches": matches_data,
            "total": total,
            "page": page,
            "size": size,
        }
    }


@router.post("/ai-analyze")
def ai_analyze(league: str = Query(...)):
    """AI分析联赛规律"""
    table_name = get_table_name(league)
    if not table_name:
        return {"code": 404, "message": "联赛不存在"}
    
    conn = get_db()
    c = conn.cursor()
    
    c.execute(f'''
        SELECT 
            COUNT(*) as total,
            SUM(CASE WHEN home_score > away_score THEN 1 ELSE 0 END) as home_wins,
            SUM(CASE WHEN home_score = away_score THEN 1 ELSE 0 END) as draws,
            AVG(home_score + away_score) as avg_goals
        FROM {table_name} WHERE home_score IS NOT NULL
    ''')
    
    row = c.fetchone()
    total = row['total'] or 0
    
    conn.close()
    
    if total == 0:
        return {"code": 0, "data": {"message": "暂无数据"}}
    
    home_rate = (row['home_wins'] or 0) / total * 100
    draw_rate = (row['draws'] or 0) / total * 100
    away_rate = 100 - home_rate - draw_rate
    
    return {
        "code": 0,
        "data": {
            "total_matches": total,
            "home_win_rate": round(home_rate, 1),
            "draw_rate": round(draw_rate, 1),
            "away_win_rate": round(away_rate, 1),
            "avg_total_goals": round(row['avg_goals'], 2),
            "analysis": f"该联赛主队胜率{home_rate:.1f}%，平局率{draw_rate:.1f}%，客队胜率{away_rate:.1f}%"
        }
    }


# 兼容旧接口
def get_history_db(league_id=None):
    """兼容旧接口"""
    return get_db()


def scan_leagues():
    """兼容旧接口"""
    result = []
    conn = get_db()
    c = conn.cursor()
    
    for league_code, table_name in LEAGUE_TABLE_MAP.items():
        try:
            c.execute(f'SELECT COUNT(*) FROM {table_name}')
            count = c.fetchone()[0]
            if count > 0:
                result.append({
                    "id": league_code,
                    "name": LEAGUE_NAMES.get(league_code, league_code),
                })
        except:
            pass
    
    conn.close()
    return result
