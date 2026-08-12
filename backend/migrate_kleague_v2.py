"""
K联赛历史数据迁移脚本（修正版）
使用正确的模型字段名
"""
import sqlite3
import os
import sys
from datetime import datetime
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models.league_data_models import LeagueSeason, TeamSeasonStats, LeagueMatch

# 路径配置
HISTORY_DB = 'e:/AI编程/彩票系统V1.0（qoder）/database/K联赛/kleague.db'
LEAGUE_CODE = 'K1'
LEAGUE_NAME = 'K联赛'

# K联赛球队中文名称映射（完整版）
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
}

def get_chinese_name(english_name: str) -> str:
    if not english_name:
        return english_name
    return TEAM_NAME_MAP.get(english_name, english_name)

def migrate_kleague_history():
    """迁移K联赛历史数据"""
    db = SessionLocal()
    
    try:
        if not os.path.exists(HISTORY_DB):
            print(f"历史数据库不存在: {HISTORY_DB}")
            return
        
        hist_conn = sqlite3.connect(HISTORY_DB)
        hist_conn.text_factory = str
        hist_cursor = hist_conn.cursor()
        
        print("开始迁移K联赛历史数据...")
        print("=" * 50)
        
        # 获取所有赛季
        hist_cursor.execute("SELECT DISTINCT season FROM matches ORDER BY season")
        seasons = [row[0] for row in hist_cursor.fetchall()]
        print(f"发现 {len(seasons)} 个赛季: {seasons}")
        
        # 获取球队映射 - 优先使用中文映射表
        hist_cursor.execute("SELECT id, name_cn, name_en FROM teams")
        team_id_map = {}
        for team_id, name_cn, name_en in hist_cursor.fetchall():
            # 优先使用映射表中的中文名，如果没有则使用原始name_en
            chinese_name = get_chinese_name(name_en)
            team_id_map[team_id] = chinese_name
        print(f"加载了 {len(team_id_map)} 支球队")
        
        # 处理每个赛季
        for season in seasons:
            print(f"\n迁移赛季: {season}")
            
            # 获取该赛季的比赛
            hist_cursor.execute("""
                SELECT id, round, match_date, match_time, home_team_id, away_team_id, 
                       home_score, away_score, status
                FROM matches 
                WHERE season = ? AND status = 'completed'
                ORDER BY match_date, round
            """, (season,))
            
            matches = hist_cursor.fetchall()
            print(f"  已完成比赛: {len(matches)} 场")
            
            if not matches:
                continue
            
            # 统计该赛季球队
            teams_in_season = set()
            for match in matches:
                home_id = match[4]
                away_id = match[5]
                teams_in_season.add(team_id_map.get(home_id, f'Team_{home_id}'))
                teams_in_season.add(team_id_map.get(away_id, f'Team_{away_id}'))
            
            team_count = len(teams_in_season)
            print(f"  赛季球队数: {team_count}")
            
            # 创建赛季记录
            existing_season = db.query(LeagueSeason).filter(
                LeagueSeason.league_code == LEAGUE_CODE,
                LeagueSeason.season == season
            ).first()
            
            if not existing_season:
                season_record = LeagueSeason(
                    league_code=LEAGUE_CODE,
                    league_name=LEAGUE_NAME,
                    season=season,
                    season_name=f'{season}赛季',
                    team_count=team_count,
                    current_round=0,
                    is_current=1 if season == '2026' else 0
                )
                db.add(season_record)
                db.commit()
            
            # 初始化球队统计
            team_stats = defaultdict(lambda: {
                'played': 0, 'wins': 0, 'draws': 0, 'losses': 0,
                'goals_for': 0, 'goals_against': 0, 'points': 0,
                'home_played': 0, 'home_wins': 0, 'home_draws': 0, 'home_losses': 0,
                'home_goals_for': 0, 'home_goals_against': 0,
                'away_played': 0, 'away_wins': 0, 'away_draws': 0, 'away_losses': 0,
                'away_goals_for': 0, 'away_goals_against': 0,
            })
            
            # 处理每场比赛
            for match in matches:
                match_id, round_name, match_date, _, home_id, away_id, home_score, away_score, status = match
                
                home_name = team_id_map.get(home_id, f'Team_{home_id}')
                away_name = team_id_map.get(away_id, f'Team_{away_id}')
                
                # 处理NULL比分
                home_score = home_score or 0
                away_score = away_score or 0
                
                # 更新主队统计
                ts = team_stats[home_name]
                ts['played'] += 1
                ts['goals_for'] += home_score
                ts['goals_against'] += away_score
                ts['home_played'] += 1
                ts['home_goals_for'] += home_score
                ts['home_goals_against'] += away_score
                
                # 更新客队统计
                ts = team_stats[away_name]
                ts['played'] += 1
                ts['goals_for'] += away_score
                ts['goals_against'] += home_score
                ts['away_played'] += 1
                ts['away_goals_for'] += away_score
                ts['away_goals_against'] += home_score
                
                # 判断胜平负
                if home_score > away_score:
                    team_stats[home_name]['wins'] += 1
                    team_stats[home_name]['points'] += 3
                    team_stats[home_name]['home_wins'] += 1
                    team_stats[away_name]['losses'] += 1
                    team_stats[away_name]['away_losses'] += 1
                elif home_score < away_score:
                    team_stats[away_name]['wins'] += 1
                    team_stats[away_name]['points'] += 3
                    team_stats[away_name]['away_wins'] += 1
                    team_stats[home_name]['losses'] += 1
                    team_stats[home_name]['home_losses'] += 1
                else:
                    team_stats[home_name]['draws'] += 1
                    team_stats[home_name]['points'] += 1
                    team_stats[home_name]['home_draws'] += 1
                    team_stats[away_name]['draws'] += 1
                    team_stats[away_name]['points'] += 1
                    team_stats[away_name]['away_draws'] += 1
                
                # 解析日期字符串为datetime对象
                if isinstance(match_date, str):
                    match_date = datetime.strptime(match_date, '%Y-%m-%d')
                
                # 保存比赛记录
                match_record = LeagueMatch(
                    league_code=LEAGUE_CODE,
                    season=season,
                    round_name=round_name,
                    match_date=match_date,
                    home_team=home_name,
                    away_team=away_name,
                    home_score=home_score,
                    away_score=away_score,
                    status='finished'
                )
                db.add(match_record)
            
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
                    home_played=stats['home_played'],
                    home_wins=stats['home_wins'],
                    home_draws=stats['home_draws'],
                    home_losses=stats['home_losses'],
                    home_goals_for=stats['home_goals_for'],
                    home_goals_against=stats['home_goals_against'],
                    away_played=stats['away_played'],
                    away_wins=stats['away_wins'],
                    away_draws=stats['away_draws'],
                    away_losses=stats['away_losses'],
                    away_goals_for=stats['away_goals_for'],
                    away_goals_against=stats['away_goals_against'],
                )
                db.add(stats_record)
            
            db.commit()
            print(f"  赛季 {season} 迁移完成!")
        
        hist_conn.close()
        print("\n" + "=" * 50)
        print("所有数据迁移完成!")
        
    except Exception as e:
        print(f"迁移失败: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    migrate_kleague_history()
