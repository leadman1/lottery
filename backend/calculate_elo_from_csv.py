"""
K联赛Elo计算脚本（修复版）
- 从2020年开始，基础Elo为1500
- 每轮结束后保存Elo快照
- Elo跨赛季累计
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

def expected_score(rating_a: float, rating_b: float) -> float:
    return 1.0 / (1.0 + 10 ** ((rating_b - rating_a) / 400))

def calculate_actual_result(home_score: int, away_score: int) -> float:
    if home_score > away_score:
        return 1.0
    elif home_score < away_score:
        return 0.0
    else:
        return 0.5

def parse_round_for_sort(round_name):
    """解析轮次名称用于排序"""
    if not round_name:
        return (0, 0)
    # 处理 "第X轮" 格式
    if '第' in round_name and '轮' in round_name:
        try:
            # 提取数字
            num_str = round_name.replace('第', '').replace('轮', '').strip()
            # 处理 "冠军组" "保级组" 等前缀
            if '冠军' in round_name:
                return (1, int(num_str) if num_str.isdigit() else 0)
            elif '保级' in round_name:
                return (2, int(num_str) if num_str.isdigit() else 0)
            else:
                return (0, int(num_str) if num_str.isdigit() else 0)
        except:
            pass
    return (0, 0)

def calculate_elo(league_code: str):
    """计算并保存Elo"""
    db = SessionLocal()
    
    try:
        print(f"开始计算 {league_code} 联赛Elo...")
        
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
        
        print(f"发现 {len(seasons)} 个赛季: {seasons}")
        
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
            ).order_by(LeagueMatch.match_date, LeagueMatch.round_number).all()
            
            if not matches:
                print(f"  赛季 {season} 没有比赛")
                continue
            
            # 按round_name分组，保持原有顺序
            matches_by_round = defaultdict(list)
            for match in matches:
                round_key = match.round_name if match.round_name else f"round_{match.round_number}"
                matches_by_round[round_key].append(match)
            
            # 按日期和轮次名称排序
            sorted_round_keys = []
            for key in matches_by_round.keys():
                sorted_round_keys.append(key)
            # 排序：先按日期，然后按轮次类型
            sorted_round_keys.sort(key=lambda k: (
                matches_by_round[k][0].match_date if matches_by_round[k] else datetime.now(),
                parse_round_for_sort(k)
            ))
            
            print(f"  赛季 {season} 有 {len(sorted_round_keys)} 轮")
            
            round_counter = 0
            for round_key in sorted_round_keys:
                round_matches = matches_by_round[round_key]
                round_counter += 1
                
                # 获取该轮第一个比赛的日期
                first_match_date = round_matches[0].match_date if round_matches else datetime.now()
                
                # 处理该轮每场比赛
                for match in round_matches:
                    home_team = match.home_team
                    away_team = match.away_team
                    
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
                    actual_result = calculate_actual_result(match.home_score or 0, match.away_score or 0)
                    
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
                        round_number=round_counter,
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
                        round_number=round_counter,
                        elo_before=away_elo_before,
                        elo_after=elo_current[away_team],
                        elo_change=away_elo_change,
                        opponent_elo_before=home_elo_before,
                        actual_result=1 - actual_result
                    )
                    db.add(home_log)
                    db.add(away_log)
                
                # 该轮比赛结束后，保存Elo快照
                round_snapshot_name = round_key  # 使用原始轮次名称
                
                for team_name, elo in elo_current.items():
                    round_snapshot = TeamEloRound(
                        league_code=league_code,
                        season=season,
                        team_name=team_name,
                        round_number=round_counter,
                        round_name=round_snapshot_name,
                        match_date=first_match_date,
                        elo=elo
                    )
                    db.add(round_snapshot)
                
                print(f"  第{round_counter}轮 ({round_key}) 完成，{len(elo_current)} 支球队Elo快照")
                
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
        for season in seasons:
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
    calculate_elo("K1")
