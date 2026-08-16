"""
从韩K联CSV导入数据（修正版）
- 直接使用CSV原始中文队名，不做映射
"""
import csv
import os
import sys
from datetime import datetime
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models.league_data_models import LeagueSeason, TeamSeasonStats, LeagueMatch
from app.models.team_elo_v2 import TeamEloCurrent, TeamEloLog, TeamEloRound

# 联赛配置
LEAGUE_CODE = 'K1'
LEAGUE_NAME = 'K联赛'

# CSV文件路径
CSV_PATH = r'C:\Users\Administrator\WorkBuddy\20260524112247\韩K联_数据总表_2020-2026.csv'


def parse_round_number(round_str):
    """解析轮次号"""
    if not round_str:
        return 0
    # 处理 "第X轮" 格式
    if '第' in round_str and '轮' in round_str:
        try:
            # 提取数字
            num = round_str.replace('第', '').replace('轮', '').strip()
            # 处理附加赛等
            if num.isdigit():
                return int(num)
            return 0
        except:
            pass
    return 0


def parse_score(score_str):
    """解析比分"""
    if not score_str or '-' not in score_str:
        return None, None
    try:
        parts = score_str.split('-')
        return int(parts[0].strip()), int(parts[1].strip())
    except:
        return None, None


def clean_data():
    """清空K1联赛数据"""
    db = SessionLocal()
    try:
        print('清空K1联赛数据...')
        db.query(LeagueMatch).filter(LeagueMatch.league_code == LEAGUE_CODE).delete()
        db.query(LeagueSeason).filter(LeagueSeason.league_code == LEAGUE_CODE).delete()
        db.query(TeamSeasonStats).filter(TeamSeasonStats.league_code == LEAGUE_CODE).delete()
        db.query(TeamEloCurrent).filter(TeamEloCurrent.league_code == LEAGUE_CODE).delete()
        db.query(TeamEloLog).filter(TeamEloLog.league_code == LEAGUE_CODE).delete()
        db.query(TeamEloRound).filter(TeamEloRound.league_code == LEAGUE_CODE).delete()
        db.commit()
        print('清空完成!')
    finally:
        db.close()


def import_from_csv():
    """从CSV导入数据 - 直接使用原始中文名称"""
    db = SessionLocal()
    
    try:
        if not os.path.exists(CSV_PATH):
            print(f'CSV文件不存在: {CSV_PATH}')
            return
        
        print(f'开始导入CSV数据: {CSV_PATH}')
        
        # 读取CSV
        with open(CSV_PATH, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            
            # 按赛季分组
            matches_by_season = defaultdict(list)
            teams_by_season = defaultdict(set)
            
            for row in reader:
                season = row.get('赛季', '').strip()
                if not season:
                    continue
                
                # 直接使用原始中文队名！
                home_team = row.get('主队', '').strip()
                away_team = row.get('客队', '').strip()
                round_str = row.get('轮次', '').strip()
                match_date = row.get('比赛日期', '').strip()
                score_str = row.get('全场比分', '').strip()
                
                # 解析比分
                home_score, away_score = parse_score(score_str)
                
                # 解析日期
                try:
                    if match_date:
                        match_date_obj = datetime.strptime(match_date, '%Y-%m-%d')
                    else:
                        match_date_obj = datetime.now()
                except:
                    match_date_obj = datetime.now()
                
                # 解析轮次
                round_number = parse_round_number(round_str)
                
                # 存储数据
                match_data = {
                    'season': season,
                    'round_number': round_number,
                    'round_name': round_str,
                    'match_date': match_date_obj,
                    'home_team': home_team,
                    'away_team': away_team,
                    'home_score': home_score,
                    'away_score': away_score,
                    # 赔率数据
                    'aomen_handicap': row.get('澳初_盘口', ''),
                    'aomen_home_odds': row.get('澳初_上盘水', ''),
                    'aomen_away_odds': row.get('澳初_下盘水', ''),
                    'euro_initial_win': row.get('欧初_胜', ''),
                    'euro_initial_draw': row.get('欧初_平', ''),
                    'euro_initial_lose': row.get('欧初_负', ''),
                    'euro_final_win': row.get('欧终_胜', ''),
                    'euro_final_draw': row.get('欧终_平', ''),
                    'euro_final_lose': row.get('欧终_负', ''),
                }
                
                matches_by_season[season].append(match_data)
                teams_by_season[season].add(home_team)
                teams_by_season[season].add(away_team)
            
            # 导入每个赛季
            total_matches = 0
            for season in sorted(matches_by_season.keys()):
                print(f'\n导入赛季: {season}')
                matches = matches_by_season[season]
                teams = teams_by_season[season]
                
                print(f'  球队列表: {sorted(teams)}')
                
                # 创建赛季记录
                season_record = LeagueSeason(
                    league_code=LEAGUE_CODE,
                    league_name=LEAGUE_NAME,
                    season=season,
                    season_name=f'{season}赛季',
                    team_count=len(teams),
                    current_round=0,
                    is_current=1 if season == '2026' else 0
                )
                db.add(season_record)
                db.commit()
                
                # 初始化球队统计
                team_stats = defaultdict(lambda: {
                    'played': 0, 'wins': 0, 'draws': 0, 'losses': 0,
                    'goals_for': 0, 'goals_against': 0, 'points': 0,
                })
                
                # 按日期排序比赛
                sorted_matches = sorted(matches, key=lambda x: (x['match_date'], x['round_number']))
                
                # 保存比赛记录
                for m in sorted_matches:
                    match_record = LeagueMatch(
                        league_code=LEAGUE_CODE,
                        season=season,
                        round_number=m['round_number'],
                        round_name=m['round_name'],
                        match_date=m['match_date'],
                        home_team=m['home_team'],
                        away_team=m['away_team'],
                        home_score=m['home_score'],
                        away_score=m['away_score'],
                        status='finished' if m['home_score'] is not None else 'scheduled'
                    )
                    db.add(match_record)
                    
                    # 更新统计
                    if m['home_score'] is not None and m['away_score'] is not None:
                        home, away = m['home_team'], m['away_team']
                        hs, as_ = m['home_score'], m['away_score']
                        
                        team_stats[home]['played'] += 1
                        team_stats[away]['played'] += 1
                        team_stats[home]['goals_for'] += hs
                        team_stats[home]['goals_against'] += as_
                        team_stats[away]['goals_for'] += as_
                        team_stats[away]['goals_against'] += hs
                        
                        if hs > as_:
                            team_stats[home]['wins'] += 1
                            team_stats[home]['points'] += 3
                            team_stats[away]['losses'] += 1
                        elif hs < as_:
                            team_stats[away]['wins'] += 1
                            team_stats[away]['points'] += 3
                            team_stats[home]['losses'] += 1
                        else:
                            team_stats[home]['draws'] += 1
                            team_stats[home]['points'] += 1
                            team_stats[away]['draws'] += 1
                            team_stats[away]['points'] += 1
                
                # 保存球队统计
                for team_name, stats in team_stats.items():
                    stats_record = TeamSeasonStats(
                        league_code=LEAGUE_CODE,
                        season=season,
                        team_name=team_name,
                        played=stats['played'],
                        wins=stats['wins'],
                        draws=stats['draws'],
                        losses=stats['losses'],
                        goals_for=stats['goals_for'],
                        goals_against=stats['goals_against'],
                        goal_diff=stats['goals_for'] - stats['goals_against'],
                        points=stats['points'],
                    )
                    db.add(stats_record)
                
                db.commit()
                print(f'  导入 {len(matches)} 场比赛, {len(teams)} 支球队')
                total_matches += len(matches)
            
            print(f'\n总计导入 {total_matches} 场比赛')
        
    except Exception as e:
        print(f'导入失败: {e}')
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()


if __name__ == '__main__':
    print('='*50)
    print('韩K联CSV数据导入（修正版）')
    print('='*50)
    
    # 1. 清空数据
    clean_data()
    
    # 2. 导入CSV
    import_from_csv()
    
    print('\n数据导入完成!')
