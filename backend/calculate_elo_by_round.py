"""
K联赛Elo计算脚本（按轮次计算）
- 从2009年开始，基础Elo为1500
- 每轮结束后保存Elo快照
- 每个赛季独立计算，Elo跨赛季累计
"""
import os
import sys
from datetime import datetime
from collections import defaultdict

from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models.team_elo_v2 import TeamEloCurrent, TeamEloLog, TeamEloRound
from app.models.league_data_models import LeagueMatch

# Elo参数
K_FACTOR = 32  # K值
HOME_ADVANTAGE = 50  # 主场优势
INITIAL_ELO = 1500  # 初始Elo

# K联赛球队中文名称映射
TEAM_NAME_MAP = {
    "Ulsan Hyundai": "蔚山现代",
    "Jeonbuk Hyundai": "全北现代",
    "Pohang Steelers": "浦项制铁",
    "FC Seoul": "FC首尔",
    "Suwon Bluewings": "水原三星蓝翼",
    "Seoul FC": "FC首尔",
    "Daegu FC": "大邱FC",
    "Incheon United": "仁川联",
    "Gangwon FC": "江原FC",
    "Seongnam Chunma": "城南FC",
    "Suwon City": "水原城",
    "Gimcheon Sangmu": "金泉尚武",
    "Gwangju FC": "光州FC",
    "Daejeon Citizen": "大田韩亚市民",
    "Jeju Utd": "济州联",
    "Gyeongnam": "庆南FC",
    "Jeonnam Dragons": "全南天龙",
    "Sangju Sangmu": "尚州尚武",
    "Anyang": "安养FC",
    "Bucheon": "富川FC1995",
    "Busan Park": "釜山IPark",
    "Daejon Citizen": "大田市民",
}

def get_chinese_name(english_name: str) -> str:
    if not english_name:
        return english_name
    return TEAM_NAME_MAP.get(english_name, english_name)

def expected_score(rating_a: float, rating_b: float) -> float:
    return 1.0 / (1.0 + 10 ** ((rating_b - rating_a) / 400))

def calculate_actual_result(home_score: int, away_score: int) -> float:
    if home_score > away_score:
        return 1.0
    elif home_score < away_score:
        return 0.0
    else:
        return 0.5

def safe_int(x):
    """安全转换为整数"""
    try:
        return int(x) if x else 0
    except:
        return 0

def calculate_elo_by_round(league_code: str):
    """按轮次计算Elo，每轮结束后保存快照"""
    db = SessionLocal()
    
    try:
        print(f"开始按轮次计算 {league_code} 联赛Elo...")
        
        # 清空该联赛的Elo记录
        print("清空旧的Elo记录...")
        db.query(TeamEloLog).filter(TeamEloLog.league_code == league_code).delete()
        db.query(TeamEloCurrent).filter(TeamEloCurrent.league_code == league_code).delete()
        db.query(TeamEloRound).filter(TeamEloRound.league_code == league_code).delete()
        db.commit()
        
        # 获取所有赛季
        seasons_data = db.execute(text(
            f"SELECT DISTINCT season FROM league_match WHERE league_code='{league_code}' ORDER BY season"
        )).fetchall()
        seasons = [s[0] for s in seasons_data]
        
        print(f"发现 {len(seasons)} 个赛季")
        
        # 全局Elo字典（跨赛季累计）
        elo_current = {}  # {team_name: elo}
        
        for season in seasons:
            print(f"\n处理赛季: {season}")
            
            # 获取该赛季所有已完成比赛
            matches = db.query(LeagueMatch).filter(
                LeagueMatch.league_code == league_code,
                LeagueMatch.season == season,
                LeagueMatch.status == 'finished',
                LeagueMatch.home_score.isnot(None)
            ).order_by(LeagueMatch.match_date).all()
            
            if not matches:
                print(f"  赛季 {season} 没有比赛")
                continue
            
            # 按轮次分组（优先使用round_number，如果没有则按日期）
            matches_by_round = defaultdict(list)
            for match in matches:
                # 优先使用round_number，否则使用日期
                if match.round_number and match.round_number > 0:
                    round_key = match.round_number
                else:
                    round_key = str(match.match_date)[:10] if match.match_date else 'unknown'
                matches_by_round[round_key].append(match)
            
            # 按轮次排序处理
            sorted_rounds = sorted(matches_by_round.keys())
            print(f"  赛季 {season} 有 {len(sorted_rounds)} 轮")
            
            for round_key in sorted_rounds:
                round_matches = matches_by_round[round_key]
                
                # 获取轮次信息
                round_num = round_key if isinstance(round_key, int) else 0
                for match in round_matches:
                    if match.round_number and match.round_number > round_num:
                        round_num = match.round_number
                
                # 处理该轮每场比赛
                for match in round_matches:
                    home_team = get_chinese_name(match.home_team)
                    away_team = get_chinese_name(match.away_team)
                    
                    # 初始化球队Elo
                    if home_team not in elo_current:
                        elo_current[home_team] = INITIAL_ELO
                    if away_team not in elo_current:
                        elo_current[away_team] = INITIAL_ELO
                    
                    home_elo_before = elo_current[home_team]
                    away_elo_before = elo_current[away_team]
                    
                    # 计算期望得分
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
                
                # 该轮比赛结束后，保存Elo快照
                round_display_num = round_num if round_num > 0 else (sorted_rounds.index(round_key) + 1)
                round_name = f"第{round_display_num}轮"
                
                for team_name, elo in elo_current.items():
                    round_snapshot = TeamEloRound(
                        league_code=league_code,
                        season=season,
                        team_name=team_name,
                        round_number=round_display_num,
                        round_name=round_name,
                        match_date=round_matches[0].match_date,
                        elo=elo
                    )
                    db.add(round_snapshot)
                
                print(f"  {round_name} 完成，{len(elo_current)} 支球队Elo快照")
                
                # 每轮提交一次
                db.commit()
        
        # 保存当前Elo
        print("\n保存当前Elo...")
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
        
        # 显示部分结果
        print("\n当前Elo排名 (Top 10):")
        sorted_elo = sorted(elo_current.items(), key=lambda x: x[1], reverse=True)
        for i, (team, elo) in enumerate(sorted_elo[:10], 1):
            print(f"  {i}. {team}: {elo:.1f}")
        
        # 显示各赛季轮数
        print("\n各赛季轮数:")
        for season in seasons[:5]:
            rounds = db.execute(text(
                f"SELECT COUNT(DISTINCT round_number) FROM team_elo_round WHERE league_code='{league_code}' AND season='{season}'"
            )).fetchone()[0]
            print(f"  {season}: {rounds} 轮")
        
    except Exception as e:
        print(f"计算失败: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    calculate_elo_by_round("K1")
