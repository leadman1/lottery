"""
K联赛Elo计算脚本
从2009年开始，基础Elo为1500，按时间顺序处理每场比赛
"""
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models.team_elo_v2 import TeamEloCurrent, TeamEloLog
from app.models.league_data_models import LeagueMatch

# Elo参数
K_FACTOR = 32  # K值
HOME_ADVANTAGE = 50  # 主场优势
INITIAL_ELO = 1500  # 初始Elo

# K联赛球队中文名称映射
TEAM_NAME_MAP = {
    # 标准强队
    "Ulsan Hyundai": "蔚山现代",
    "Jeonbuk Hyundai": "全北现代",
    "Pohang Steelers": "浦项制铁",
    "FC Seoul": "FC首尔",
    "Suwon Bluewings": "水原三星蓝翼",
    "Seoul FC": "FC首尔",
    
    # 中游球队
    "Daegu FC": "大邱FC",
    "Incheon United": "仁川联",
    "Gangwon FC": "江原FC",
    "Seongnam Chunma": "城南FC",
    "Suwon City": "水原城",
    "Gimcheon Sangmu": "金泉尚武",
    "Gwangju FC": "光州FC",
    "Daejeon Citizen": "大田韩亚市民",
    "Jeju Utd": "济州联",
    
    # 历史球队
    "Gyeongnam": "庆南FC",
    "Jeonnam Dragons": "全南天龙",
    "Sangju Sangmu": "尚州尚武",
    "Anyang": "安养FC",
    "Bucheon": "富川FC1995",
    "Busan Park": "釜山IPark",
    "Daejon Citizen": "大田市民",
    
    # 名称变体
    "Suwon": "水原三星蓝翼",
    "Pohang": "浦项制铁",
    "Ulsan": "蔚山现代",
    "Jeonbuk": "全北现代",
    "Daegu": "大邱FC",
    "Incheon": "仁川联",
    "Gangwon": "江原FC",
    "Jeju": "济州联",
}

def get_chinese_name(english_name: str) -> str:
    """获取中文名称"""
    if not english_name:
        return english_name
    return TEAM_NAME_MAP.get(english_name, english_name)

def expected_score(rating_a: float, rating_b: float) -> float:
    """计算期望得分"""
    return 1.0 / (1.0 + 10 ** ((rating_b - rating_a) / 400))

def calculate_actual_result(home_score: int, away_score: int) -> float:
    """计算实际结果 (1=胜, 0.5=平, 0=负)"""
    if home_score > away_score:
        return 1.0
    elif home_score < away_score:
        return 0.0
    else:
        return 0.5

def calculate_elo_for_league(league_code: str):
    """计算整个联赛的Elo"""
    db = SessionLocal()
    
    try:
        print(f"开始计算 {league_code} 联赛Elo...")
        
        # 清空该联赛的Elo记录
        print("清空旧的Elo记录...")
        db.query(TeamEloLog).filter(TeamEloLog.league_code == league_code).delete()
        db.query(TeamEloCurrent).filter(TeamEloCurrent.league_code == league_code).delete()
        db.commit()
        
        # 获取所有比赛，按日期排序
        matches = db.query(LeagueMatch).filter(
            LeagueMatch.league_code == league_code,
            LeagueMatch.status == 'finished',
            LeagueMatch.home_score.isnot(None)
        ).order_by(LeagueMatch.match_date, LeagueMatch.round_name).all()
        
        print(f"共 {len(matches)} 场比赛")
        
        # 存储当前Elo
        elo_current = {}  # {team_name: elo}
        
        # 处理每场比赛
        for i, match in enumerate(matches):
            # 转换为中文名
            home_team = get_chinese_name(match.home_team)
            away_team = get_chinese_name(match.away_team)
            
            # 初始化球队Elo（如果不存在）
            if home_team not in elo_current:
                elo_current[home_team] = INITIAL_ELO
            if away_team not in elo_current:
                elo_current[away_team] = INITIAL_ELO
            
            # 获取比赛前的Elo
            home_elo_before = elo_current[home_team]
            away_elo_before = elo_current[away_team]
            
            # 计算期望得分（考虑主场优势）
            home_expected = expected_score(home_elo_before + HOME_ADVANTAGE, away_elo_before)
            away_expected = expected_score(away_elo_before, home_elo_before + HOME_ADVANTAGE)
            
            # 计算实际结果
            actual_result = calculate_actual_result(match.home_score, match.away_score)
            
            # 计算Elo变化
            home_elo_change = K_FACTOR * (actual_result - home_expected)
            away_elo_change = K_FACTOR * ((1 - actual_result) - away_expected)
            
            # 更新Elo
            elo_current[home_team] = home_elo_before + home_elo_change
            elo_current[away_team] = away_elo_before + away_elo_change
            
            # 记录Elo变化日志
            home_log = TeamEloLog(
                league_code=league_code,
                team_name=home_team,
                opponent=away_team,
                is_home=True,
                match_date=match.match_date,
                round_number=match.round_number,
                elo_before=home_elo_before,
                elo_after=elo_current[home_team],
                elo_change=home_elo_change,
                opponent_elo_before=away_elo_before,
                actual_result=actual_result
            )
            away_log = TeamEloLog(
                league_code=league_code,
                team_name=away_team,
                opponent=home_team,
                is_home=False,
                match_date=match.match_date,
                round_number=match.round_number,
                elo_before=away_elo_before,
                elo_after=elo_current[away_team],
                elo_change=away_elo_change,
                opponent_elo_before=home_elo_before,
                actual_result=1 - actual_result
            )
            db.add(home_log)
            db.add(away_log)
            
            # 每100场比赛打印进度
            if (i + 1) % 100 == 0:
                print(f"  已处理 {i + 1}/{len(matches)} 场比赛")
        
        # 保存当前Elo
        print("保存当前Elo...")
        for team_name, elo in elo_current.items():
            team_elo = TeamEloCurrent(
                league_code=league_code,
                team_name=team_name,
                elo_rating=elo,
                updated_at=datetime.now()
            )
            db.add(team_elo)
        
        db.commit()
        
        print(f"\nElo计算完成!")
        print(f"共处理 {len(matches)} 场比赛")
        print(f"共 {len(elo_current)} 支球队")
        
        # 显示部分Elo结果
        print("\n当前Elo排名 (Top 10):")
        sorted_elo = sorted(elo_current.items(), key=lambda x: x[1], reverse=True)
        for i, (team, elo) in enumerate(sorted_elo[:10], 1):
            print(f"  {i}. {team}: {elo:.1f}")
        
    except Exception as e:
        print(f"计算失败: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    calculate_elo_for_league("K1")
