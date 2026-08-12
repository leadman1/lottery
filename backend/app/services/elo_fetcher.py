"""
ELO评分采集服务
支持ClubElo API和内置固定ELO值
"""
import requests
import re
from datetime import datetime
from typing import Optional, Dict, List
from sqlalchemy.orm import Session
from app.models.team import Team, TeamEloHistory
import logging

logger = logging.getLogger(__name__)

# ClubElo API配置
CLUBELO_BASE_URL = "http://api.clubelo.com"

# 内置ELO评分（基于球队实力水平，1500为联赛平均水平）
# 这些值基于历史表现和当前实力评估
FIXED_ELO_VALUES = {
    # K联赛球队
    '蔚山现代': 1680,
    '全北现代': 1650,
    '浦项制铁': 1580,
    '济州SK': 1550,
    '大邱FC': 1530,
    'FC首尔': 1520,
    '水原FC': 1500,
    '光州FC': 1490,
    '江原FC': 1480,
    '仁川联': 1470,
    '大田市民': 1450,
    '金泉尚武': 1500,
    '首尔FC': 1520,
    '安养FC': 1420,
    '富川FC': 1450,
    
    # 挪超球队
    '博德闪耀': 1720,
    '莫尔德': 1650,
    '罗森博格': 1620,
    '布兰': 1580,
    '维京': 1550,
    '利勒斯特罗姆': 1520,
    '利勒斯特': 1520,
    '瓦勒伦加': 1500,
    '汉坎': 1480,
    '奥勒松': 1450,
    '萨普斯堡': 1500,
    '特罗姆瑟': 1480,
    '腓特烈': 1450,
    '桑纳菲': 1420,
    '奥斯KFUM': 1400,
    '斯达': 1380,
    
    # 瑞典超球队
    '马尔默': 1680,
    '赫根': 1580,
    '索尔纳': 1560,
    '佐加顿斯': 1550,
    '埃夫斯堡': 1540,
    '天狼星': 1500,
    '哥德堡': 1500,
    '哈马比': 1500,
    '卡尔马': 1480,
    '米亚尔比': 1470,
    '韦斯特罗': 1460,
    '代格福什': 1450,
    '盖斯': 1450,
    '布鲁马波': 1420,
    '哈尔姆斯': 1400,
    '厄格里特': 1380,
    
    # 芬超球队
    '赫尔辛基': 1650,
    '库奥皮奥': 1520,
    '瓦萨': 1500,
    '玛丽港': 1500,
    'TPS图尔': 1480,
    'AC奥卢': 1470,
    '拉赫蒂': 1460,
    '克里斯蒂': 1450,
    '国际图尔': 1440,
    '塞伊奈': 1430,
    '雅罗': 1420,
    '坦山猫': 1400,
    '赫尔火花': 1390,
    
    # 美职联球队
    '洛杉矶FC': 1650,
    '纽约城': 1580,
    '西雅图': 1550,
    '洛杉矶银河': 1520,
    '洛城银河': 1520,
    '亚特兰大联': 1550,
    '奥斯汀FC': 1500,
    '达拉斯': 1500,
    '哥伦布': 1480,
    '波特兰': 1470,
    '盐湖城': 1460,
    '圣何塞': 1450,
    '温哥华': 1450,
    '圣迭戈FC': 1440,
    '迈阿密国际': 1430,
    '迈国际': 1430,
    '夏洛特FC': 1420,
    '芝加哥': 1420,
    '圣路易城': 1400,
    '里莫': 1380,
    '多伦多': 1400,
    
    # 巴甲球队
    '弗拉门戈': 1750,
    '帕尔梅拉斯': 1720,
    '圣保罗': 1650,
    '科林蒂安': 1600,
    '弗鲁米嫩塞': 1580,
    '格雷米奥': 1580,
    '巴西国际': 1560,
    '桑托斯': 1550,
    '巴竞技': 1520,
    '米拉索尔': 1480,
    '沙佩科': 1450,
    '维多利亚': 1420,
    
    # 英超球队
    '曼城': 1950,
    '阿森纳': 1880,
    '利物浦': 1860,
    '曼联': 1780,
    '切尔西': 1750,
    '热刺': 1720,
    
    # 德甲球队
    '拜仁': 1920,
    '多特蒙德': 1830,
    'RB莱比锡': 1750,
    '勒沃库森': 1720,
    
    # 西甲球队
    '皇家马德里': 1930,
    '巴塞罗那': 1900,
    '马德里竞技': 1800,
    '塞维利亚': 1720,
    
    # 意甲球队
    '国际米兰': 1850,
    'AC米兰': 1820,
    '尤文图斯': 1800,
    '那不勒斯': 1750,
    
    # 法甲球队
    '巴黎圣日耳曼': 1880,
    '马赛': 1720,
    '摩纳哥': 1700,
    '里昂': 1680,
}

# 球队名称映射（中文名 -> 英文名，用于ClubElo查询）
TEAM_NAME_MAPPING = {
    # K联赛球队
    '蔚山现代': 'Ulsan',
    '全北现代': 'Jeonbuk',
    'FC首尔': 'Seoul',
    '首尔FC': 'Seoul',
    '浦项制铁': 'Pohang',
    '大邱FC': 'Daegu',
    '济州SK': 'Jeju',
    '水原三星': 'Suwon Samsung',
    '江原FC': 'Gangwon',
    '光州FC': 'Gwangju',
    '仁川联': 'Incheon',
    '大田市民': 'Daejeon',
    '城南FC': 'Seongnam',
    
    # 挪超球队
    '博德闪耀': 'Bodo/Glimt',
    '莫尔德': 'Molde',
    '罗森博格': 'Rosenborg',
    '维京': 'Viking',
    '布兰': 'Brann',
    '利勒斯特罗姆': 'Lillestrom',
    
    # 英超球队
    '曼联': 'Man United',
    '曼城': 'Man City',
    '利物浦': 'Liverpool',
    '切尔西': 'Chelsea',
    '阿森纳': 'Arsenal',
    '热刺': 'Tottenham',
    
    # 德甲球队
    '拜仁': 'Bayern',
    '多特蒙德': 'Dortmund',
    'RB莱比锡': 'RB Leipzig',
    '勒沃库森': 'Leverkusen',
    
    # 西甲球队
    '巴塞罗那': 'Barcelona',
    '皇家马德里': 'Real Madrid',
    '马德里竞技': 'Atletico',
    '塞维利亚': 'Sevilla',
    
    # 意甲球队
    '国际米兰': 'Inter',
    'AC米兰': 'Milan',
    '尤文图斯': 'Juventus',
    '那不勒斯': 'Napoli',
    
    # 法甲球队
    '巴黎圣日耳曼': 'Paris SG',
    '马赛': 'Marseille',
    '摩纳哥': 'Monaco',
    '里昂': 'Lyon',
}

# 联赛对应的ClubElo国家/联赛代码
LEAGUE_MAPPING = {
    'K联赛': 'South Korea',
    '韩职': 'South Korea',
    '挪超': 'Norway',
    '英超': 'England',
    '德甲': 'Germany',
    '西甲': 'Spain',
    '意甲': 'Italy',
    '法甲': 'France',
    '葡超': 'Portugal',
    '荷甲': 'Netherlands',
    '巴甲': 'Brazil',
    '美职联': 'USA',
}


class EloFetcher:
    """ELO评分采集器"""
    
    def __init__(self, db: Session):
        self.db = db
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def get_fixed_elo(self, team_name: str) -> Optional[float]:
        """获取固定ELO值"""
        return FIXED_ELO_VALUES.get(team_name)
    
    def fetch_team_elo(self, team_name_en: str) -> Optional[Dict]:
        """
        从ClubElo获取球队ELO评分（如果API可用）
        返回: {'elo': float, 'rank': int, 'country': str, 'level': str}
        """
        try:
            url = f"{CLUBELO_BASE_URL}/{team_name_en}"
            logger.info(f"请求ClubElo API: {url}")
            
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200:
                lines = response.text.strip().split('\n')
                # 跳过表头，查找最新数据
                for line in reversed(lines[1:]):
                    parts = line.split(',')
                    if len(parts) >= 4 and parts[3].strip():
                        try:
                            elo = float(parts[3].strip())
                            if elo > 0:  # 确保是有效数据
                                return {
                                    'elo': elo,
                                    'rank': int(parts[2].strip()) if parts[2].strip() else None,
                                    'country': parts[1].strip() if len(parts) > 1 else None,
                                    'level': parts[0].strip() if len(parts) > 0 else None,
                                    'raw_data': parts
                                }
                        except (ValueError, IndexError):
                            continue
                
                logger.warning(f"ClubElo API返回空数据: {team_name_en}")
                return None
            
            logger.warning(f"ClubElo API返回状态码: {response.status_code}")
            return None
            
        except Exception as e:
            logger.error(f"获取球队ELO失败: {team_name_en} - {str(e)}")
            return None
    
    def fetch_country_teams(self, country: str) -> List[Dict]:
        """获取某个国家的所有球队ELO评分"""
        try:
            url = f"{CLUBELO_BASE_URL}/{country}"
            logger.info(f"请求ClubElo国家数据: {url}")
            
            response = self.session.get(url, timeout=15)
            
            if response.status_code == 200:
                teams = []
                lines = response.text.strip().split('\n')
                
                for line in lines[1:]:  # 跳过表头
                    parts = line.split(',')
                    if len(parts) >= 4 and parts[3].strip():
                        try:
                            elo = float(parts[3].strip())
                            if elo > 0:
                                teams.append({
                                    'name': parts[0].strip(),
                                    'country': parts[1].strip() if len(parts) > 1 else None,
                                    'rank': int(parts[2].strip()) if parts[2].strip() else None,
                                    'elo': elo,
                                })
                        except (ValueError, IndexError):
                            continue
                
                return teams
            
            return []
            
        except Exception as e:
            logger.error(f"获取国家球队数据失败: {country} - {str(e)}")
            return []
    
    def update_team_elo(self, team_id: int, elo_data: Dict, season: str = "2024-2025", source: str = "fixed") -> dict:
        """更新球队ELO评分（同赛季数据未变则跳过，有变化则记录历史）
        返回: {'updated': bool, 'skipped': bool, 'reason': str}
        """
        try:
            team = self.db.query(Team).filter(Team.id == team_id).first()
            if not team:
                logger.error(f"球队不存在: {team_id}")
                return {'updated': False, 'skipped': False, 'reason': '球队不存在'}
            
            new_elo = elo_data['elo']
            
            # 判断是否需要更新：同赛季且ELO值未变则跳过
            if team.elo_season == season and team.elo_rating == new_elo:
                logger.debug(f"球队 {team.name} 赛季{season} ELO未变化({new_elo})，跳过")
                return {'updated': False, 'skipped': True, 'reason': '同赛季数据未变化'}
            
            old_elo = team.elo_rating
            
            # 更新当前ELO
            team.elo_rating = new_elo
            team.elo_season = season
            team.elo_updated_at = datetime.now()
            team.elo_source = source
            
            # 有变化时记录历史（用于后期复盘）
            history = TeamEloHistory(
                team_id=team_id,
                season=season,
                elo_rating=new_elo,
                rank=elo_data.get('rank'),
                source=source,
                source_url=f"{CLUBELO_BASE_URL}/{TEAM_NAME_MAPPING.get(team.name, team.name)}" if source == 'clubelo' else None,
                collected_at=datetime.now()
            )
            self.db.add(history)
            
            self.db.commit()
            logger.info(f"更新球队ELO: {team.name} {old_elo} -> {new_elo} (来源: {source}, 赛季: {season})")
            return {'updated': True, 'skipped': False, 'reason': f'ELO从{old_elo}变为{new_elo}'}
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"更新球队ELO失败: {str(e)}")
            return {'updated': False, 'skipped': False, 'reason': str(e)}
    
    def fetch_and_update_team(self, team_id: int, season: str = "2024-2025") -> Optional[Dict]:
        """获取并更新单个球队的ELO评分"""
        team = self.db.query(Team).filter(Team.id == team_id).first()
        if not team:
            logger.error(f"球队不存在: {team_id}")
            return None
        
        elo_data = None
        source = "fixed"
        
        # 首先尝试从固定值获取
        fixed_elo = self.get_fixed_elo(team.name)
        if fixed_elo:
            elo_data = {'elo': fixed_elo, 'rank': None}
            source = "fixed"
        else:
            # 尝试从ClubElo获取
            team_name_en = TEAM_NAME_MAPPING.get(team.name)
            if team_name_en:
                clubelo_data = self.fetch_team_elo(team_name_en)
                if clubelo_data and clubelo_data.get('elo'):
                    elo_data = clubelo_data
                    source = "clubelo"
        
        if not elo_data or not elo_data.get('elo'):
            logger.warning(f"无法获取球队 {team.name} 的ELO数据")
            return None
        
        # 更新数据库
        result = self.update_team_elo(team_id, elo_data, season, source)
        return {
            'team_name': team.name,
            'elo': elo_data['elo'],
            'rank': elo_data.get('rank'),
            'season': season,
            'source': source,
            'updated': result.get('updated', False),
            'skipped': result.get('skipped', False),
            'reason': result.get('reason', ''),
        }
    
    def fetch_and_update_league(self, league: str, season: str = "2024-2025") -> List[Dict]:
        """获取并更新某个联赛所有球队的ELO评分"""
        results = []
        
        # 获取联赛对应的所有球队
        teams = self.db.query(Team).filter(Team.league == league).all()
        
        for team in teams:
            result = self.fetch_and_update_team(team.id, season)
            if result:
                results.append(result)
        
        logger.info(f"联赛 {league} ELO更新完成: {len(results)}/{len(teams)} 成功")
        return results
    
    def get_team_elo_history(self, team_id: int) -> List[Dict]:
        """获取球队的ELO历史记录"""
        history = self.db.query(TeamEloHistory)\
            .filter(TeamEloHistory.team_id == team_id)\
            .order_by(TeamEloHistory.season.desc())\
            .all()
        
        return [
            {
                'id': h.id,
                'season': h.season,
                'elo_rating': h.elo_rating,
                'rank': h.rank,
                'source': h.source,
                'collected_at': h.collected_at.isoformat() if h.collected_at else None
            }
            for h in history
        ]
    
    def update_all_teams(self, season: str = "2024-2025") -> Dict:
        """更新所有球队的ELO评分"""
        all_teams = self.db.query(Team).all()
        
        results = []
        updated_count = 0
        skipped_count = 0
        for team in all_teams:
            result = self.fetch_and_update_team(team.id, season)
            if result:
                results.append(result)
                if result.get('updated'):
                    updated_count += 1
                elif result.get('skipped'):
                    skipped_count += 1
        
        return {
            'total_teams': len(all_teams),
            'updated': updated_count,
            'skipped': skipped_count,
            'results': results
        }

