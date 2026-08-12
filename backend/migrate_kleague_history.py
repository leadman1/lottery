"""
K联赛历史数据迁移脚本
从 kleague.db 迁移到 football_prediction_v2.db

迁移内容：
1. 联赛赛季信息 (league_season)
2. 球队赛季统计 (team_season_stats)  
3. 联赛比赛记录 (league_match)
4. Elo历史变化 (team_elo_log)
5. 当前Elo (team_elo_current)
"""
import sqlite3
import os
import sys
from datetime import datetime

# 添加backend到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, engine
from app.models.league_data_models import LeagueSeason, TeamSeasonStats, LeagueMatch, LeagueStats
from app.models.team_elo_v2 import TeamEloCurrent, TeamEloLog, TeamEloRound
from app.database import Base

# 历史数据库路径
HISTORY_DB = os.path.join('..', 'database', 'K联赛', 'kleague.db')

# 联赛代码
LEAGUE_CODE = 'K1'

def migrate_kleague_history():
    """迁移K联赛历史数据"""
    
    # 连接历史数据库
    if not os.path.exists(HISTORY_DB):
        print(f"Error: History database not found: {HISTORY_DB}")
        return
    
    history_conn = sqlite3.connect(HISTORY_DB)
    history_cursor = history_conn.cursor()
    
    # 创建新数据库会话
    db = SessionLocal()
    
    try:
        # 获取所有赛季
        history_cursor.execute('''
            SELECT DISTINCT season FROM matches ORDER BY season
        ''')
        seasons = [row[0] for row in history_cursor.fetchall()]
        print(f"Found {len(seasons)} seasons: {seasons}")
        
        # 统计迁移进度
        total_matches = 0
        total_teams = 0
        
        for season in seasons:
            print(f"\n{'='*50}")
            print(f"Migrating season: {season}")
            print(f"{'='*50}")
            
            # 检查赛季是否已完全迁移（league_season + team_season_stats + league_match）
            existing_season = db.query(LeagueSeason).filter(
                LeagueSeason.league_code == LEAGUE_CODE,
                LeagueSeason.season == season
            ).first()
            
            existing_matches = db.query(LeagueMatch).filter(
                LeagueMatch.league_code == LEAGUE_CODE,
                LeagueMatch.season == season
            ).count()
            
            existing_teams = db.query(TeamSeasonStats).filter(
                TeamSeasonStats.league_code == LEAGUE_CODE,
                TeamSeasonStats.season == season
            ).count()
            
            # 如果数据已存在，跳过
            if existing_season and existing_matches > 0 and existing_teams > 0:
                print(f"  Already migrated: {existing_matches} matches, {existing_teams} teams")
                continue
            
            # 1. 创建赛季记录
            season_record = existing_season
            if not season_record:
                season_record = LeagueSeason(
                    league_code=LEAGUE_CODE,
                    league_name='K联赛',
                    season=season,
                    season_name=f'{season}赛季',
                    team_count=0,
                    current_round=0,
                    is_current=1 if season == '2026' else 0
                )
                db.add(season_record)
                db.commit()
                print(f"  Created season: {season}")
            
            # 2. 获取该赛季所有球队
            history_cursor.execute('''
                SELECT DISTINCT t.id, t.name_cn, t.name_en
                FROM matches m
                JOIN teams t ON (m.home_team_id = t.id OR m.away_team_id = t.id)
                WHERE m.season = ?
            ''', (season,))
            teams = history_cursor.fetchall()
            print(f"  Found {len(teams)} teams")
            total_teams += len(teams)
            
            # 创建球队映射: old_id -> team_name
            team_map = {t[0]: t[1] for t in teams}
            
            # 3. 获取该赛季所有比赛
            history_cursor.execute('''
                SELECT id, round, match_date, home_team_id, away_team_id, 
                       home_score, away_score, status
                FROM matches 
                WHERE season = ?
                ORDER BY match_date
            ''', (season,))
            matches = history_cursor.fetchall()
            print(f"  Found {len(matches)} matches")
            total_matches += len(matches)
            
            # 4. 计算球队赛季统计
            team_stats = {}
            for team_id, team_name in team_map.items():
                team_stats[team_name] = {
                    'played': 0, 'wins': 0, 'draws': 0, 'losses': 0,
                    'goals_for': 0, 'goals_against': 0,
                    'home_played': 0, 'home_wins': 0, 'home_draws': 0, 'home_losses': 0,
                    'home_goals_for': 0, 'home_goals_against': 0,
                    'away_played': 0, 'away_wins': 0, 'away_draws': 0, 'away_losses': 0,
                    'away_goals_for': 0, 'away_goals_against': 0,
                }
            
            # 5. 处理每场比赛
            for match in matches:
                match_id, round_num, match_date, home_id, away_id, home_score, away_score, status = match
                
                home_name = team_map.get(home_id, f'Team_{home_id}')
                away_name = team_map.get(away_id, f'Team_{away_id}')
                
                # 处理NULL比分
                home_score = home_score or 0
                away_score = away_score or 0
                
                # 更新主队统计
                if home_name in team_stats:
                    ts = team_stats[home_name]
                    if status == 'completed':
                        ts['played'] += 1
                        ts['home_played'] += 1
                        ts['goals_for'] += home_score
                        ts['goals_against'] += away_score
                        ts['home_goals_for'] += home_score
                        ts['home_goals_against'] += away_score
                        if home_score > away_score:
                            ts['wins'] += 1
                            ts['home_wins'] += 1
                        elif home_score == away_score:
                            ts['draws'] += 1
                            ts['home_draws'] += 1
                        else:
                            ts['losses'] += 1
                            ts['home_losses'] += 1
                
                # 更新客队统计
                if away_name in team_stats:
                    ts = team_stats[away_name]
                    if status == 'completed':
                        ts['played'] += 1
                        ts['away_played'] += 1
                        ts['goals_for'] += away_score
                        ts['goals_against'] += home_score
                        ts['away_goals_for'] += away_score
                        ts['away_goals_against'] += home_score
                        if away_score > home_score:
                            ts['wins'] += 1
                            ts['away_wins'] += 1
                        elif home_score == away_score:
                            ts['draws'] += 1
                            ts['away_draws'] += 1
                        else:
                            ts['losses'] += 1
                            ts['away_losses'] += 1
                
                # 创建比赛记录
                match_record = LeagueMatch(
                    match_id=f"K1_{season}_{match_id}",
                    league_code=LEAGUE_CODE,
                    season=season,
                    round_number=round_num or 0,
                    round_name=f"第{round_num or 0}轮" if round_num else "未知",
                    home_team=home_name,
                    away_team=away_name,
                    home_score=home_score if status == 'completed' else None,
                    away_score=away_score if status == 'completed' else None,
                    match_date=datetime.strptime(match_date, '%Y-%m-%d') if match_date else datetime.now(),
                    status='finished' if status == 'completed' else ('scheduled' if status == 'scheduled' else 'playing')
                )
                db.add(match_record)
            
            # 6. 保存球队赛季统计
            # 计算积分和排名
            for team_name, ts in team_stats.items():
                ts['points'] = ts['wins'] * 3 + ts['draws'] * 1
            
            # 按积分排序
            sorted_teams = sorted(team_stats.items(), key=lambda x: (-x[1]['points'], -(x[1]['goals_for'] - x[1]['goals_against'])))
            
            for position, (team_name, ts) in enumerate(sorted_teams, 1):
                # 检查是否已存在
                existing = db.query(TeamSeasonStats).filter(
                    TeamSeasonStats.league_code == LEAGUE_CODE,
                    TeamSeasonStats.season == season,
                    TeamSeasonStats.team_name == team_name
                ).first()
                
                if not existing:
                    stats_record = TeamSeasonStats(
                        league_code=LEAGUE_CODE,
                        season=season,
                        team_name=team_name,
                        position=position,
                        points=ts['points'],
                        played=ts['played'],
                        wins=ts['wins'],
                        draws=ts['draws'],
                        losses=ts['losses'],
                        goals_for=ts['goals_for'],
                        goals_against=ts['goals_against'],
                        goal_diff=ts['goals_for'] - ts['goals_against'],
                        home_played=ts['home_played'],
                        home_wins=ts['home_wins'],
                        home_draws=ts['home_draws'],
                        home_losses=ts['home_losses'],
                        home_goals_for=ts['home_goals_for'],
                        home_goals_against=ts['home_goals_against'],
                        away_played=ts['away_played'],
                        away_wins=ts['away_wins'],
                        away_draws=ts['away_draws'],
                        away_losses=ts['away_losses'],
                        away_goals_for=ts['away_goals_for'],
                        away_goals_against=ts['away_goals_against'],
                        elo_rating=1500.0,  # 初始Elo，后续计算
                        elo_initial=1500.0
                    )
                    db.add(stats_record)
            
            # 更新赛季球队数
            season_record.team_count = len(team_stats)
            
            db.commit()
            print(f"  Committed {len(team_stats)} teams, {len(matches)} matches for season {season}")
        
        print(f"\n{'='*50}")
        print(f"Migration completed!")
        print(f"  Total seasons: {len(seasons)}")
        print(f"  Total teams: {total_teams}")
        print(f"  Total matches: {total_matches}")
        
    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
        import traceback
        traceback.print_exc()
    finally:
        history_conn.close()
        db.close()

if __name__ == '__main__':
    migrate_kleague_history()
