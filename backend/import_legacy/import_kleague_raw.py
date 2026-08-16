"""
从韩K联CSV导入数据（完全保持原始数据）
- 直接使用CSV原始字段，不做任何修改
- round_name 完全保持原样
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

LEAGUE_CODE = 'K1'
LEAGUE_NAME = 'K联赛'
CSV_PATH = r'C:\Users\Administrator\WorkBuddy\20260524112247\韩K联_数据总表_2020-2026.csv'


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
    """从CSV导入数据 - 完全保持原始数据"""
    db = SessionLocal()
    
    try:
        if not os.path.exists(CSV_PATH):
            print(f'CSV文件不存在: {CSV_PATH}')
            return
        
        print(f'开始导入CSV数据: {CSV_PATH}')
        
        with open(CSV_PATH, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            
            matches_by_season = defaultdict(list)
            teams_by_season = defaultdict(set)
            
            for row in reader:
                season = row.get('赛季', '').strip()
                if not season:
                    continue
                
                # 完全保持原始数据，不做任何修改
                home_team = row.get('主队', '').strip()
                away_team = row.get('客队', '').strip()
                round_name = row.get('轮次', '').strip()  # 原始轮次名称
                match_date = row.get('比赛日期', '').strip()
                score_str = row.get('全场比分', '').strip()
                
                home_score, away_score = parse_score(score_str)
                
                try:
                    if match_date:
                        match_date_obj = datetime.strptime(match_date, '%Y-%m-%d')
                    else:
                        match_date_obj = datetime.now()
                except:
                    match_date_obj = datetime.now()
                
                match_data = {
                    'season': season,
                    'round_name': round_name,  # 完全保持原始名称
                    'match_date': match_date_obj,
                    'home_team': home_team,
                    'away_team': away_team,
                    'home_score': home_score,
                    'away_score': away_score,
                }
                
                matches_by_season[season].append(match_data)
                teams_by_season[season].add(home_team)
                teams_by_season[season].add(away_team)
            
            total_matches = 0
            for season in sorted(matches_by_season.keys()):
                print(f'\n导入赛季: {season}')
                matches = matches_by_season[season]
                teams = teams_by_season[season]
                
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
                
                # 按日期排序
                sorted_matches = sorted(matches, key=lambda x: (x['match_date'], x['round_name']))
                
                # 保存比赛记录（round_number根据round_name解析）
                for m in sorted_matches:
                    # 解析round_number用于排序
                    rn = 0
                    rn_str = m['round_name']
                    if rn_str:
                        # 提取数字
                        import re
                        nums = re.findall(r'\d+', rn_str)
                        if nums:
                            rn = int(nums[0])
                            # 处理冠军组、保级组等
                            if '冠军' in rn_str:
                                rn = 100 + rn
                            elif '保级' in rn_str:
                                rn = 200 + rn
                            elif '附加' in rn_str:
                                rn = 300 + rn
                    
                    match_record = LeagueMatch(
                        league_code=LEAGUE_CODE,
                        season=season,
                        round_number=rn,
                        round_name=m['round_name'],  # 原始名称
                        match_date=m['match_date'],
                        home_team=m['home_team'],
                        away_team=m['away_team'],
                        home_score=m['home_score'],
                        away_score=m['away_score'],
                        status='finished' if m['home_score'] is not None else 'scheduled'
                    )
                    db.add(match_record)
                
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
    print('韩K联CSV数据导入（保持原始数据）')
    print('='*50)
    clean_data()
    import_from_csv()
    print('\n数据导入完成!')
