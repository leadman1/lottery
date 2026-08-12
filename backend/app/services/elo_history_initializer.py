"""
独立Elo评分系统 - 历史数据初始化器

从各联赛历史数据库批量初始化Elo评分
"""
import os
import sqlite3
from typing import Dict, List, Tuple
from datetime import datetime, date
from sqlalchemy.orm import Session

from app.models.league_elo import LeagueElo, LeagueEloHistory, LeagueEloConfig
from app.services.independent_elo import IndependentEloCalculator


# 联赛代码映射
LEAGUE_CODE_MAP = {
    "K联赛": "K1",
    "K2联赛": "K2",
    "英超": "EPL",
    "西甲": "LALIGA",
    "意甲": "SERIEA",
    "德甲": "BUNDESLIGA",
    "德乙": "BUNDESLIGA2",
    "法甲": "LIGUE1",
    "法乙": "LIGUE2",
    "荷甲": "EREDIVISIE",
    "荷乙": "EREDIVISIE2",
    "葡超": "PRIMERA",
    "瑞超历史数据": "SWE",
    "瑞超": "SWE",
    "挪超": "NOR",
    "芬超": "FIN",
    "苏超": "SCO",
    "英冠": "CHAMPIONSHIP",
    "英联杯": "EFL",
    "欧冠": "UCL",
    "欧联杯": "UEL",
    "巴西甲": "BRA",
    "巴西杯": "BRA_CUP",
    "日职": "J1",
    "日职乙": "J2",
}

# 主场优势参数（根据联赛特点调整）
LEAGUE_HOME_ADVANTAGE = {
    "K1": 60,      # K联赛主场优势较低
    "K2": 55,
    "EPL": 65,     # 英超主场优势中等
    "LALIGA": 70,   # 西甲主场优势较高
    "SERIEA": 68,
    "BUNDESLIGA": 72,  # 德甲主场优势最高
    "BUNDESLIGA2": 65,
    "LIGUE1": 70,
    "LIGUE2": 68,
    "EREDIVISIE": 65,
    "EREDIVISIE2": 60,
    "PRIMERA": 68,
    "SWE": 60,     # 瑞超
    "NOR": 65,     # 挪超
    "FIN": 55,     # 芬超主场优势较低
    "SCO": 65,     # 苏超
    "CHAMPIONSHIP": 62,
    "EFL": 55,
    "UCL": 50,     # 欧冠主场优势较低
    "UEL": 52,
    "BRA": 60,
    "BRA_CUP": 55,
    "J1": 55,      # 日职主场优势较低
    "J2": 52,
}


class EloHistoryInitializer:
    """
    历史数据初始化器
    
    功能：
    1. 扫描 database/ 目录下的各联赛数据库
    2. 按时间顺序处理每场比赛
    3. 逐步累积计算各队Elo
    4. 存储到独立Elo表
    """
    
    def __init__(self, db: Session, db_root: str = None):
        self.db = db
        # db_root: 指向 e:\AI编程\彩票系统V1.0（qoder）\database
        if db_root:
            self.db_root = db_root
        else:
            # __file__ = backend/app/services/elo_history_initializer.py
            # dirname(__file__) = backend/app/services
            # dirname(dirname(__file__)) = backend/app
            # dirname(dirname(dirname(__file__))) = backend
            # dirname(dirname(dirname(dirname(__file__)))) = 项目根目录
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
            self.db_root = os.path.join(project_root, 'database')
    
    def initialize_all_leagues(self) -> Dict[str, dict]:
        """
        初始化所有联赛的Elo
        
        Returns:
            {league_code: {status, team_count, match_count, message}}
        """
        results = {}
        
        # 扫描数据库目录
        if not os.path.exists(self.db_root):
            return {"error": f"数据库目录不存在: {self.db_root}"}
        
        for league_name in os.listdir(self.db_root):
            league_path = os.path.join(self.db_root, league_name)
            if not os.path.isdir(league_path):
                continue
            
            history_db = os.path.join(league_path, 'history.db')
            if not os.path.exists(history_db):
                continue
            
            league_code = LEAGUE_CODE_MAP.get(league_name, league_name[:4].upper())
            
            try:
                result = self.initialize_league(league_code, league_name, history_db)
                results[league_code] = result
            except Exception as e:
                results[league_code] = {
                    "status": "error",
                    "message": str(e)
                }
        
        return results
    
    def initialize_league(
        self,
        league_code: str,
        league_name: str,
        db_path: str
    ) -> dict:
        """
        初始化单个联赛的Elo
        
        Args:
            league_code: 联赛代码
            league_name: 联赛名称
            db_path: 历史数据库路径
        
        Returns:
            {status, team_count, match_count, message}
        """
        # 读取比赛数据
        matches = self._read_matches(db_path)
        if not matches:
            return {
                "status": "skipped",
                "message": "无有效比赛数据"
            }
        
        # 按时间排序
        matches.sort(key=lambda x: x['date'])
        
        # 获取联赛参数
        home_advantage = LEAGUE_HOME_ADVANTAGE.get(league_code, 65)
        
        # 创建或更新联赛配置
        self._upsert_config(league_code, league_name, home_advantage, len(matches))
        
        # 创建计算器
        calculator = IndependentEloCalculator(self.db, league_code, league_name)
        
        # 按时间顺序处理每场比赛
        processed_count = 0
        for match in matches:
            if match['home_score'] is not None and match['away_score'] is not None:
                try:
                    calculator.update_elo_from_result(
                        home_team_name=match['home_team'],
                        away_team_name=match['away_team'],
                        home_score=match['home_score'],
                        away_score=match['away_score'],
                        match_id=match.get('id'),
                        match_date=match.get('date')
                    )
                    processed_count += 1
                except Exception as e:
                    print(f"处理比赛失败: {match['home_team']} vs {match['away_team']}: {e}")
        
        # 提交更改
        self.db.commit()
        
        # 获取球队数量
        team_count = self.db.query(LeagueElo).filter(
            LeagueElo.league_code == league_code
        ).count()
        
        return {
            "status": "success",
            "team_count": team_count,
            "match_count": processed_count,
            "message": f"成功处理 {processed_count} 场比赛，{team_count} 支球队"
        }
    
    def _read_matches(self, db_path: str) -> List[Dict]:
        """
        从历史数据库读取比赛数据
        
        Returns:
            [{home_team, away_team, home_score, away_score, date, id}, ...]
        """
        matches = []
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        try:
            # 检查表结构
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [t[0] for t in cursor.fetchall()]
            
            # 尝试不同的表名和列名
            table_name = None
            home_col = None
            away_col = None
            score_home_col = None
            score_away_col = None
            date_col = None
            
            if 'matches' in tables:
                table_name = 'matches'
            elif '历史总表' in tables:
                table_name = '历史总表'
            
            if table_name:
                # 获取列名
                cursor.execute(f"PRAGMA table_info({table_name})")
                all_cols = cursor.fetchall()
                # cols = {列名: 列信息tuple}
                cols = {c[1]: c for c in all_cols}
                col_names = {c[1] for c in all_cols}  # 所有列名集合
                
                # 映射列名（查找存在的列）
                home_options = ['home_team', '主队', 'home']
                away_options = ['away_team', '客队', 'away']
                score_home_options = ['score_home', '主队得分', 'home_score']
                score_away_options = ['score_away', '客队得分', 'away_score']
                date_options = ['match_date', '比赛日期', 'date']
                
                home_col = next((c for c in home_options if c in col_names), None)
                away_col = next((c for c in away_options if c in col_names), None)
                score_home_col = next((c for c in score_home_options if c in col_names), None)
                score_away_col = next((c for c in score_away_options if c in col_names), None)
                date_col = next((c for c in date_options if c in col_names), None)
                
                if home_col and away_col and score_home_col and score_away_col:
                    # 读取数据
                    select_cols = [home_col, away_col, score_home_col, score_away_col]
                    if date_col:
                        select_cols.append(date_col)
                    
                    col_str = ', '.join(select_cols)
                    cursor.execute(f"SELECT {col_str} FROM {table_name}")
                    rows = cursor.fetchall()
                    
                    for row in rows:
                        match = {
                            'home_team': row[0],
                            'away_team': row[1],
                            'home_score': row[2],
                            'away_score': row[3],
                        }
                        if len(row) > 4 and date_col:
                            # 解析日期字符串
                            date_val = row[4]
                            if isinstance(date_val, str):
                                # 尝试解析日期字符串
                                for fmt in ['%Y-%m-%d', '%Y/%m/%d', '%Y%m%d']:
                                    try:
                                        match['date'] = datetime.strptime(date_val, fmt)
                                        break
                                    except ValueError:
                                        continue
                                else:
                                    match['date'] = datetime.now()  # 默认值
                            elif isinstance(date_val, (datetime, date)):
                                match['date'] = date_val if isinstance(date_val, datetime) else datetime.combine(date_val, datetime.min.time())
                            else:
                                match['date'] = datetime.now()
                        matches.append(match)
            
        finally:
            conn.close()
        
        return matches
    
    def _upsert_config(self, league_code: str, league_name: str, home_advantage: float, match_count: int):
        """创建或更新联赛配置"""
        config = self.db.query(LeagueEloConfig).filter(
            LeagueEloConfig.league_code == league_code
        ).first()
        
        if config:
            config.league_name = league_name
            config.home_advantage = home_advantage
            config.match_count = match_count
            config.is_initialized = 1
            config.last_updated = datetime.now()
        else:
            config = LeagueEloConfig(
                league_code=league_code,
                league_name=league_name,
                initial_elo=1500.0,
                k_value=32.0,
                home_advantage=home_advantage,
                match_count=match_count,
                is_initialized=1,
                last_updated=datetime.now()
            )
            self.db.add(config)
        
        self.db.flush()
    
    def get_initialization_status(self) -> List[Dict]:
        """获取所有联赛的初始化状态"""
        configs = self.db.query(LeagueEloConfig).all()
        return [c.to_dict() for c in configs]
    
    def reset_league(self, league_code: str) -> dict:
        """重置指定联赛的Elo数据"""
        # 删除历史记录
        self.db.query(LeagueEloHistory).filter(
            LeagueEloHistory.league_code == league_code
        ).delete()
        
        # 删除Elo数据
        self.db.query(LeagueElo).filter(
            LeagueElo.league_code == league_code
        ).delete()
        
        # 重置配置
        config = self.db.query(LeagueEloConfig).filter(
            LeagueEloConfig.league_code == league_code
        ).first()
        if config:
            config.is_initialized = 0
            config.team_count = 0
        
        self.db.commit()
        
        return {"status": "success", "message": f"已重置联赛 {league_code} 的Elo数据"}
