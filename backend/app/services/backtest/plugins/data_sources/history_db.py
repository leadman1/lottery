"""
历史数据库数据源 - 基于历史规律分析模块
"""
import os
import sqlite3
import glob
from typing import List, Optional, Dict, Any

from app.services.backtest.core.registry import (
    DataSourcePlugin, PluginRegistry, 
    MatchRecord, MatchSnapshot
)
from app.routers.team_names import get_team_name_cn

# 固定的联赛列表（避免乱码问题）
FIXED_LEAGUES = [
    {"id": "K_league", "name": "K联赛", "db_pattern": "K"},
    {"id": "NOR", "name": "挪超", "db_pattern": "nor"},
    {"id": "UCL", "name": "欧冠", "db_pattern": "ucl"},
    {"id": "UEL", "name": "欧联", "db_pattern": "uel"},
    {"id": "SWE", "name": "瑞典超", "db_pattern": "swe"},
    {"id": "VLS", "name": "维罗纳", "db_pattern": "vls"},
    {"id": "BRA_A", "name": "巴西甲", "db_pattern": "巴西甲"},
    {"id": "BRA_CUP", "name": "巴西杯", "db_pattern": "巴西杯"},
]


class HistoryDataSource(DataSourcePlugin):
    """
    历史数据库数据源
    使用历史规律分析模块的数据库结构
    目录结构: database/{league_folder}/{xxx}.db
    """
    name = "history_db"
    
    def __init__(self):
        # 数据库根目录: 向上7级到项目根目录，然后加database
        root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))))
        self.db_root = os.path.join(root_dir, "database")
        self._leagues = self._scan_leagues()
        self.supported_leagues = [lg["id"] for lg in self._leagues]
    
    def _get_league_name_from_db(self, db_path: str) -> str:
        """从数据库的leagues表获取联赛名称"""
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 尝试获取short_name或full_name
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='leagues'")
            if cursor.fetchone():
                # 尝试获取联赛名称
                cursor.execute("PRAGMA table_info(leagues)")
                cols = [c[1] for c in cursor.fetchall()]
                
                if 'short_name' in cols:
                    cursor.execute("SELECT short_name FROM leagues LIMIT 1")
                    row = cursor.fetchone()
                    if row and row[0]:
                        name = row[0]
                        # 检查映射表
                        if name in LEAGUE_NAME_MAP:
                            name = LEAGUE_NAME_MAP[name]
                        conn.close()
                        return name
                elif 'code' in cols:
                    cursor.execute("SELECT code FROM leagues LIMIT 1")
                    row = cursor.fetchone()
                    if row and row[0]:
                        code = row[0]
                        if code in LEAGUE_NAME_MAP:
                            conn.close()
                            return LEAGUE_NAME_MAP[code]
                        conn.close()
                        return code
            conn.close()
        except:
            pass
        return None
    
    def _scan_leagues(self) -> List[Dict[str, str]]:
        """扫描database目录下所有联赛数据库"""
        leagues = []
        if not os.path.isdir(self.db_root):
            return leagues
        
        # 扫描数据库目录下的所有数据库
        found_dbs = []  # (folder, db_path)
        for folder in os.listdir(self.db_root):
            folder_path = os.path.join(self.db_root, folder)
            if not os.path.isdir(folder_path):
                continue
            db_files = glob.glob(os.path.join(folder_path, "*.db"))
            if db_files:
                found_dbs.append((folder, db_files[0]))
        
        # 匹配固定联赛列表
        for league_def in FIXED_LEAGUES:
            pattern = league_def["db_pattern"].lower()
            for folder, db_path in found_dbs:
                folder_lower = folder.lower()
                db_name = os.path.basename(db_path).lower()
                # K联赛特殊处理：匹配K开头的文件夹
                if league_def["id"] == "K_league":
                    if folder_lower.startswith('k') or 'kleague' in db_name or 'k_league' in db_name:
                        leagues.append({
                            "id": league_def["id"],
                            "name": league_def["name"],
                            "db_path": db_path,
                        })
                        break
                # 其他联赛：检查文件夹名或数据库名是否包含模式
                elif pattern in folder_lower or pattern in db_name:
                    leagues.append({
                        "id": league_def["id"],
                        "name": league_def["name"],
                        "db_path": db_path,
                    })
                    break
        
        return leagues
    
    def _get_db_path(self, league: str) -> Optional[str]:
        """获取联赛数据库路径"""
        # 精确匹配名称
        for lg in self._leagues:
            if lg["name"] == league or lg["id"] == league:
                return lg["db_path"]
        
        # 模糊匹配名称
        for lg in self._leagues:
            if league in lg["name"] or lg["name"] in league:
                return lg["db_path"]
        
        # 模糊匹配ID
        for lg in self._leagues:
            if league in lg["id"] or lg["id"] in league:
                return lg["db_path"]
        return None
    
    def _connect(self, league: str) -> Optional[sqlite3.Connection]:
        """连接数据库"""
        db_path = self._get_db_path(league)
        if not db_path or not os.path.exists(db_path):
            return None
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def load_matches(
        self, 
        league: str, 
        start_date: str, 
        end_date: str
    ) -> List[MatchRecord]:
        """加载历史比赛"""
        conn = self._connect(league)
        if not conn:
            return []
        
        try:
            cursor = conn.cursor()
            
            # 检查表结构
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            
            if "matches" not in tables:
                return []
            
            # 获取列名
            cursor.execute("PRAGMA table_info(matches)")
            cols = {c[1]: c[1] for c in cursor.fetchall()}  # 列名映射
            
            # 确定ID列名
            id_col = "id" if "id" in cols else "match_id"
            
            # 查询比赛数据
            query = f"""
                SELECT 
                    {id_col} as match_id,
                    match_date,
                    home_team,
                    away_team,
                    score_home,
                    score_away,
                    odd_home,
                    odd_draw,
                    odd_away
                FROM matches
                WHERE match_date >= ? AND match_date <= ?
                AND score_home IS NOT NULL AND score_away IS NOT NULL
                ORDER BY match_date
            """
            
            cursor.execute(query, (start_date, end_date))
            rows = cursor.fetchall()
            
            matches = []
            for row in rows:
                matches.append(MatchRecord(
                    match_id=row["match_id"],
                    league=league,
                    match_date=row["match_date"],
                    home_team=get_team_name_cn(row["home_team"]),
                    away_team=get_team_name_cn(row["away_team"]),
                    score_home=row["score_home"],
                    score_away=row["score_away"],
                    odds_home=row["odd_home"],
                    odds_draw=row["odd_draw"],
                    odds_away=row["odd_away"],
                ))
            
            return matches
        finally:
            conn.close()
    
    def load_snapshot(self, match_id: int, match_date: str, league: str = None) -> MatchSnapshot:
        """加载某时间点的数据快照"""
        # 如果知道league，直接连接对应数据库
        if league:
            conn = self._connect(league)
            if conn:
                try:
                    cursor = conn.cursor()
                    # 获取列名
                    cursor.execute("PRAGMA table_info(matches)")
                    cols = [c[1] for c in cursor.fetchall()]
                    id_col = "id" if "id" in cols else "match_id"
                    
                    # 查询
                    cursor.execute(f"SELECT * FROM matches WHERE {id_col} = ?", (match_id,))
                    row = cursor.fetchone()
                    
                    if row:
                        snapshot = self._build_snapshot(cursor, row, match_date, league)
                        conn.close()
                        return snapshot
                except Exception as e:
                    pass
                finally:
                    conn.close()
        
        # 否则遍历查找（不推荐，除非必要）
        for lg in self._leagues:
            temp_conn = self._connect(lg["name"])
            if not temp_conn:
                temp_conn = self._connect(lg["id"])
            if temp_conn:
                try:
                    cursor = temp_conn.cursor()
                    # 获取列名
                    cursor.execute("PRAGMA table_info(matches)")
                    cols = [c[1] for c in cursor.fetchall()]
                    if "matches" not in cols:
                        continue
                    id_col = "id" if "id" in cols else "match_id"
                    
                    # 查询
                    cursor.execute(f"SELECT * FROM matches WHERE {id_col} = ?", (match_id,))
                    row = cursor.fetchone()
                    
                    if row:
                        snapshot = self._build_snapshot(cursor, row, match_date, lg["name"])
                        temp_conn.close()
                        return snapshot
                except Exception as e:
                    pass
                finally:
                    temp_conn.close()
        
        return MatchSnapshot(
            match_id=match_id,
            league=league or "unknown",
            match_date=match_date,
            home_team="unknown",
            away_team="unknown",
        )
    
    def _build_snapshot(self, cursor, row, match_date: str, league: str) -> MatchSnapshot:
        """从数据库行构建快照"""
        # 获取列名映射
        col_names = [desc[0] for desc in cursor.description]
        
        def get_val(key):
            idx = col_names.index(key) if key in col_names else None
            return row[idx] if idx is not None else None
        
        # 获取各字段值
        m_id = get_val('id') or get_val('match_id')
        m_date = get_val('match_date') or match_date
        
        # 获取英文名用于数据库查询
        home_en = get_val('home_team')
        away_en = get_val('away_team')
        home_cn = get_team_name_cn(home_en)
        away_cn = get_team_name_cn(away_en)
        
        snapshot = MatchSnapshot(
            match_id=m_id,
            league=league,
            match_date=m_date,
            home_team=home_cn,
            away_team=away_cn,
            odds_home=get_val('odd_home'),
            odds_draw=get_val('odd_draw'),
            odds_away=get_val('odd_away'),
        )
        
        # 获取连接以加载更多数据
        conn = cursor.connection
        
        # 加载近况数据（使用英文名查询，返回中文名）
        snapshot.form_home = self._load_recent_form(conn, home_en, m_date)
        snapshot.form_away = self._load_recent_form(conn, away_en, m_date)
        
        # 加载交锋历史
        snapshot.h2h_records = self._load_h2h_records(conn, home_en, away_en, m_date)
        
        # 估算Elo（使用英文名查询）
        snapshot.elo_home = self._estimate_elo(conn, home_en, m_date)
        snapshot.elo_away = self._estimate_elo(conn, away_en, m_date)
        
        return snapshot
    
    def _load_recent_form(
        self, 
        conn: sqlite3.Connection, 
        team: str, 
        before_date: str,
        limit: int = 5
    ) -> List[dict]:
        """加载近况数据"""
        cursor = conn.cursor()
        
        # 检查可用列
        cursor.execute("PRAGMA table_info(matches)")
        cols = [c[1] for c in cursor.fetchall()]
        has_score_full = 'score_full' in cols
        
        # 主队近况
        if has_score_full:
            query = """SELECT match_date, score_full, score_home, score_away
                FROM matches WHERE home_team = ? AND match_date < ? ORDER BY match_date DESC LIMIT ?"""
        else:
            query = """SELECT match_date, score_home || '-' || score_away as score_full, score_home, score_away
                FROM matches WHERE home_team = ? AND match_date < ? ORDER BY match_date DESC LIMIT ?"""
        
        cursor.execute(query, (team, before_date, limit))
        
        home_games = []
        for row in cursor.fetchall():
            score_home = row["score_home"]
            score_away = row["score_away"]
            if score_home is None or score_away is None:
                continue
            result = "D" if score_home == score_away else ("W" if score_home > score_away else "L")
            score = row["score_full"] if has_score_full else f"{score_home}-{score_away}"
            home_games.append({
                "date": row["match_date"],
                "result": result,
                "score": score,
                "is_home": True,
            })
        
        # 客队近况
        if has_score_full:
            query = """SELECT match_date, score_full, score_home, score_away
                FROM matches WHERE away_team = ? AND match_date < ? ORDER BY match_date DESC LIMIT ?"""
        else:
            query = """SELECT match_date, score_home || '-' || score_away as score_full, score_home, score_away
                FROM matches WHERE away_team = ? AND match_date < ? ORDER BY match_date DESC LIMIT ?"""
        
        cursor.execute(query, (team, before_date, limit))
        
        away_games = []
        for row in cursor.fetchall():
            score_home = row["score_home"]
            score_away = row["score_away"]
            if score_home is None or score_away is None:
                continue
            result = "L" if score_home > score_away else ("W" if score_home < score_away else "D")
            score = row["score_full"] if has_score_full else f"{score_home}-{score_away}"
            away_games.append({
                "date": row["match_date"],
                "result": result,
                "score": score,
                "is_home": False,
            })
        
        # 合并并按日期排序
        all_games = home_games + away_games
        all_games.sort(key=lambda x: x["date"], reverse=True)
        return all_games[:limit]
    
    def _load_h2h_records(
        self,
        conn: sqlite3.Connection,
        home_team: str,
        away_team: str,
        before_date: str,
        limit: int = 10
    ) -> List[dict]:
        """加载交锋历史"""
        cursor = conn.cursor()
        
        # 检查可用列
        cursor.execute("PRAGMA table_info(matches)")
        cols = [c[1] for c in cursor.fetchall()]
        has_score_full = 'score_full' in cols
        
        if has_score_full:
            query = """SELECT match_date, home_team, away_team, score_full
                FROM matches WHERE ((home_team = ? AND away_team = ?) OR (home_team = ? AND away_team = ?))
                AND match_date < ? ORDER BY match_date DESC LIMIT ?"""
        else:
            query = """SELECT match_date, home_team, away_team, score_home || '-' || score_away as score_full
                FROM matches WHERE ((home_team = ? AND away_team = ?) OR (home_team = ? AND away_team = ?))
                AND match_date < ? ORDER BY match_date DESC LIMIT ?"""
        
        cursor.execute(query, (home_team, away_team, away_team, home_team, before_date, limit))
        
        records = []
        for row in cursor.fetchall():
            records.append({
                "date": row["match_date"],
                "home": row["home_team"],
                "away": row["away_team"],
                "score": row["score_full"],
            })
        
        return records
    
    def _estimate_elo(
        self, 
        conn: sqlite3.Connection, 
        team: str, 
        before_date: str
    ) -> float:
        """估算Elo rating（简化版）"""
        cursor = conn.cursor()
        
        # 简单估算：基于胜负记录
        cursor.execute("""
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN home_team = ? AND score_home > score_away THEN 1
                    WHEN away_team = ? AND score_home < score_away THEN 1
                    ELSE 0 END) as wins
            FROM matches
            WHERE (home_team = ? OR away_team = ?) 
                AND match_date < ?
                AND score_home IS NOT NULL
        """, (team, team, team, team, before_date))
        
        row = cursor.fetchone()
        if row["total"] == 0:
            return 1500.0
        
        win_rate = row["wins"] / row["total"]
        # 简单映射：50%胜率=1500, 每+10%胜率+50 Elo
        return 1500 + (win_rate - 0.5) * 500
    
    def get_available_leagues(self) -> List[dict]:
        """获取可用联赛列表"""
        return self._leagues


# 注册插件
PluginRegistry.register_data_source("history_db", HistoryDataSource)
