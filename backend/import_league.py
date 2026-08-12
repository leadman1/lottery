# -*- coding: utf-8 -*-
"""
通用联赛数据导入脚本
支持从各联赛历史数据库导入到主数据库

使用标准:
- 联赛开发标准.md 第6.4节
- 每轮独立积分榜和Elo快照
- 轮次编号规范 (1-99常规赛, 100+季后赛)
"""
import sys
import os
import re
import sqlite3
from datetime import datetime

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, engine
from app.models.league_data_models import LeagueSeason, LeagueMatch, TeamSeasonStats
from app.models.team_elo_v2 import TeamEloCurrent, TeamEloLog, TeamEloRound, TeamEloSeasonTransition
from app.standards import extract_round_number, get_round_type, EloCalculator, StandingsCalculator
from app.services.season_transition import SeasonTransitionService, get_transition_service
from app.services.enhanced_elo import EnhancedEloCalculator, get_elo_calculator
from sqlalchemy import text


# 联赛配置 - 包含所有历史数据库
LEAGUE_CONFIGS = {
    # K联赛 - 有两个数据库
    'K1': {
        'name': 'K联赛', 
        'db_path': r'e:\AI编程\彩票系统V1.0（qoder）\database\K联赛\history.db',
        'db_files': [
            ('history.db', 'K联赛历史'),
            ('kleague.db', 'K联赛'),
        ]
    },
    # 挪超
    'NOR': {'name': '挪超', 'db_path': r'e:\AI编程\彩票系统V1.0（qoder）\database\挪超\nor.db'},
    # 荷甲
    'EREDIVISIE': {'name': '荷甲', 'db_path': r'e:\AI编程\彩票系统V1.0（qoder）\database\荷甲\eredivisie.db'},
    # 法甲
    'LIGUE1': {'name': '法甲', 'db_path': r'e:\AI编程\彩票系统V1.0（qoder）\database\法甲\ligue1.db'},
    # 法乙
    'LIGUE2': {'name': '法乙', 'db_path': r'e:\AI编程\彩票系统V1.0（qoder）\database\法乙\ligue2.db'},
    # 瑞超
    'SWE': {'name': '瑞超', 'db_path': r'e:\AI编程\彩票系统V1.0（qoder）\database\瑞超历史数据\swe.db'},
    # 芬超
    'FIN': {'name': '芬超', 'db_path': r'e:\AI编程\彩票系统V1.0（qoder）\database\芬超\vls.db'},
    # 苏超
    'SCO': {'name': '苏超', 'db_path': r'e:\AI编程\彩票系统V1.0（qoder）\database\苏超\history.db'},
    # 英冠
    'CHAMPIONSHIP': {'name': '英冠', 'db_path': r'e:\AI编程\彩票系统V1.0（qoder）\database\英冠\history.db'},
    # 英超
    'EPL': {'name': '英超', 'db_path': r'e:\AI编程\彩票系统V1.0（qoder）\database\英超\history.db'},
    # 德甲
    'BUNDESLIGA': {'name': '德甲', 'db_path': r'e:\AI编程\彩票系统V1.0（qoder）\database\德甲\history.db'},
    # 德乙
    'BUNDESLIGA2': {'name': '德乙', 'db_path': r'e:\AI编程\彩票系统V1.0（qoder）\database\德乙\history.db'},
    # 意甲
    'SERIEA': {'name': '意甲', 'db_path': r'e:\AI编程\彩票系统V1.0（qoder）\database\意甲\history.db'},
    # 西甲
    'LALIGA': {'name': '西甲', 'db_path': r'e:\AI编程\彩票系统V1.0（qoder）\database\西甲\history.db'},
    # 葡超
    'PRIMERA': {'name': '葡超', 'db_path': r'e:\AI编程\彩票系统V1.0（qoder）\database\葡超\history.db'},
    # 欧冠
    'UCL': {'name': '欧冠', 'db_path': r'e:\AI编程\彩票系统V1.0（qoder）\database\欧冠\ucl.db'},
    # 欧联杯
    'UEL': {'name': '欧联杯', 'db_path': r'e:\AI编程\彩票系统V1.0（qoder）\database\欧联杯\uel.db'},
    # 荷乙
    'EREDIVISIE2': {'name': '荷乙', 'db_path': r'e:\AI编程\彩票系统V1.0（qoder）\database\荷乙\history.db'},
    # J联赛
    'J1': {'name': 'J1联赛', 'db_path': r'e:\AI编程\彩票系统V1.0（qoder）\database\J联赛\history.db'},
    'J2': {'name': 'J2联赛', 'db_path': r'e:\AI编程\彩票系统V1.0（qoder）\database\J联赛\j2.db'},
}

# 数据格式类型
FORMAT_TYPES = {
    'standard': ['id', 'match_date', 'season', 'home_team', 'away_team', 'score_home', 'score_away'],
    'extended': ['match_id', 'season', 'round_num', 'match_date', 'home_team', 'away_team', 'score_home', 'score_away'],
    'simple': ['match_id', 'league', 'season', 'match_date', 'home_team', 'away_team', 'score_home', 'score_away'],
}


def detect_format(cursor) -> str:
    """检测数据库格式"""
    cursor.execute("PRAGMA table_info(matches)")
    cols = [r[1] for r in cursor.fetchall()]
    
    if 'id' in cols and ('round_num' in cols or 'round' in cols):
        return 'extended'
    elif 'id' in cols:
        return 'standard'
    else:
        return 'simple'


def parse_date(date_str):
    """解析日期字符串"""
    if not date_str:
        return None
    # 如果已经是日期/日期时间对象，直接返回
    if isinstance(date_str, datetime):
        return date_str
    if hasattr(date_str, 'date') and not isinstance(date_str, str):
        # datetime.date 对象，转换为 datetime
        return datetime.combine(date_str, datetime.min.time())
    # 尝试多种格式
    for fmt in ['%Y-%m-%d', '%Y/%m/%d', '%d/%m/%Y', '%m/%d/%Y']:
        try:
            return datetime.strptime(str(date_str), fmt)
        except:
            pass
    return None


def auto_assign_rounds(matches: list, league_code: str) -> list:
    """自动为没有轮次的比赛分配轮次号
    
    策略: 按日期分组，每7天或达到每轮预期比赛数时结束一轮
    对于欧洲联赛，通常每周一轮
    对于K联赛等，可能有周中赛，需要更智能分组
    """
    if not matches:
        return matches
    
    # 统计每场比赛数量（用于判断每轮比赛数）
    from collections import Counter
    import re
    
    # 获取已知轮次的比赛数量（用于估算每轮比赛数）
    known_rounds = [m for m in matches if m.get('round_number') is not None]
    if known_rounds:
        # 有已知轮次，按已知轮次计算
        round_counts = Counter(m['round_number'] for m in known_rounds)
        avg_matches_per_round = round(sum(round_counts.values()) / len(round_counts))
    else:
        # 无已知轮次，根据联赛估算
        # 联赛每轮比赛数估算
        league_team_count = {
            'K1': 12, 'K2': 11,  # K联赛
            'EPL': 20, 'CHAMPIONSHIP': 24, 'EFL': 24,  # 英超/英冠
            'BUNDESLIGA': 18, 'BUNDESLIGA2': 18,  # 德甲/德乙
            'LALIGA': 20, 'PRIMERA': 18,  # 西甲/葡超
            'LIGUE1': 20, 'LIGUE2': 20,  # 法甲/法乙
            'SERIEA': 20,  # 意甲
            'EREDIVISIE': 18, 'EREDIVISIE2': 20,  # 荷甲/荷乙
            'NOR': 16,  # 挪超
            'SWE': 16,  # 瑞超
            'FIN': 12,  # 芬超
            'SCO': 38,  # 苏超
            'UCL': 8, 'UEL': 8,  # 欧冠/欧联
        }
        team_count = league_team_count.get(league_code, 10)
        avg_matches_per_round = team_count // 2
    
    # 按日期分组
    from collections import defaultdict
    from datetime import timedelta
    
    date_matches = defaultdict(list)
    for m in matches:
        if m.get('match_date'):
            # 统一到日期字符串
            d = m['match_date']
            if isinstance(d, datetime):
                date_str = d.strftime('%Y-%m-%d')
            elif hasattr(d, 'strftime'):
                date_str = d.strftime('%Y-%m-%d')
            else:
                date_str = str(d)[:10]
            date_matches[date_str].append(m)
    
    # 按日期排序
    sorted_dates = sorted(date_matches.keys())
    
    # 为每场比赛分配轮次
    round_number = 0
    current_round_matches = []
    last_date = None
    
    for i, date_str in enumerate(sorted_dates):
        day_matches = date_matches[date_str]
        
        # 计算与上一天的天数差
        if last_date:
            days_diff = (datetime.strptime(date_str, '%Y-%m-%d') - datetime.strptime(last_date, '%Y-%m-%d')).days
        else:
            days_diff = 7  # 第一轮不等待
        
        # 如果距离上一轮已超过7天，或者当前轮累积比赛足够，或者当天比赛很多，则结束当前轮
        should_end_round = (
            (days_diff >= 7 and current_round_matches) or  # 超过7天
            len(current_round_matches) >= avg_matches_per_round * 0.8 or  # 累积够多
            len(day_matches) >= avg_matches_per_round * 0.6  # 当天够多
        )
        
        if should_end_round and current_round_matches:
            round_number += 1
            for m in current_round_matches:
                if m.get('round_number') is None:
                    m['round_number'] = round_number
                    m['round_name'] = f"第{round_number}轮"
            current_round_matches = []
        
        last_date = date_str
        
        for m in day_matches:
            # 如果有已知轮次，保持不变
            if m.get('round_number') is not None:
                m['round_name'] = f"第{int(m['round_number'])}轮"
                continue
            
            current_round_matches.append(m)
    
    # 处理剩余比赛
    if current_round_matches:
        round_number += 1
        for m in current_round_matches:
            if m.get('round_number') is None:
                m['round_number'] = round_number
                m['round_name'] = f"第{round_number}轮"
    
    return matches


def load_matches(conn: sqlite3.Connection, league_code: str, format_type: str, season: str = None) -> list:
    """加载比赛数据"""
    cursor = conn.cursor()
    
    # 构建查询
    if format_type == 'extended':
        # 检查是round_num还是round列
        cursor.execute("PRAGMA table_info(matches)")
        cols_list = [r[1] for r in cursor.fetchall()]
        round_col = 'round_num' if 'round_num' in cols_list else 'round'
        cols = f'id, season, {round_col}, match_date, home_team, away_team, score_home, score_away, ht_result'
        where = ''
        if season:
            where = f" WHERE season='{season}'"
    elif format_type == 'standard':
        cols = 'id, season, match_date, home_team, away_team, score_home, score_away, ht_result'
        where = ''
        if season:
            where = f" WHERE season='{season}'"
    else:
        cols = 'match_id, season, match_date, home_team, away_team, score_home, score_away, ht_result'
        where = ''
        if season:
            where = f" WHERE season='{season}'"
    
    cursor.execute(f"SELECT {cols} FROM matches{where} ORDER BY match_date")
    
    matches = []
    for row in cursor.fetchall():
        if format_type == 'extended':
            match_id_orig, s, round_num, match_date, home, away, score_h, score_a, ht = row
            round_num = int(round_num) if round_num else None
            round_name = f"第{round_num}轮" if round_num else None
        elif format_type == 'standard':
            match_id_orig, s, match_date, home, away, score_h, score_a, ht = row
            round_num = None
            round_name = None
        else:
            match_id_orig, s, match_date, home, away, score_h, score_a, ht = row
            round_num = None
            round_name = None
        
        # 生成唯一match_id: league_code + original_id
        match_id = f"{league_code}_{match_id_orig}"
        
        # 解析日期
        parsed_date = parse_date(match_date)
        
        if score_h is not None and score_a is not None:
            status = 'finished'
        else:
            status = 'scheduled'
        
        matches.append({
            'match_id': str(match_id),
            'league_code': league_code,
            'season': str(s),
            'round_number': round_num,
            'round_name': round_name,
            'match_date': parsed_date,
            'home_team': home,
            'away_team': away,
            'home_score': score_h,
            'away_score': score_a,
            'status': status,
        })
    
    return matches


def import_league(league_code: str, season: str = None, clear_existing: bool = False):
    """导入单个联赛数据"""
    config = LEAGUE_CONFIGS.get(league_code)
    if not config:
        print(f"[ERROR] Unknown league: {league_code}")
        return False
    
    db_path = config['db_path']
    if not os.path.exists(db_path):
        print(f"[ERROR] Database not found: {db_path}")
        return False
    
    print(f"\n{'='*60}")
    print(f"Importing {config['name']} ({league_code})")
    print(f"{'='*60}")
    
    # 连接源数据库
    src_conn = sqlite3.connect(db_path)
    src_cursor = src_conn.cursor()
    
    # 检测格式
    format_type = detect_format(src_cursor)
    print(f"Detected format: {format_type}")
    
    # 获取赛季列表
    src_cursor.execute("SELECT DISTINCT season FROM matches ORDER BY season")
    seasons = [r[0] for r in src_cursor.fetchall()]
    print(f"Available seasons: {seasons}")
    
    # 如果没有指定赛季，导入所有赛季
    target_seasons = [season] if season else seasons
    
    # 连接目标数据库
    db = SessionLocal()
    
    try:
        # 确保联赛配置存在
        for s in target_seasons:
            league_season = db.query(LeagueSeason).filter(
                LeagueSeason.league_code == league_code,
                LeagueSeason.season == str(s)
            ).first()
            
            if not league_season:
                league_season = LeagueSeason(
                    league_code=league_code,
                    league_name=config['name'],
                    season=str(s),
                    is_current=(s == target_seasons[-1])
                )
                db.add(league_season)
                db.commit()
        
        total_imported = 0
        
        for s in target_seasons:
            print(f"\n--- Season: {s} ---")
            
            # 清除现有数据
            if clear_existing:
                db.query(LeagueMatch).filter(
                    LeagueMatch.league_code == league_code,
                    LeagueMatch.season == str(s)
                ).delete()
                db.query(TeamSeasonStats).filter(
                    TeamSeasonStats.league_code == league_code,
                    TeamSeasonStats.season == str(s)
                ).delete()
                db.query(TeamEloRound).filter(
                    TeamEloRound.league_code == league_code,
                    TeamEloRound.season == str(s)
                ).delete()
                db.commit()
            
            # 加载比赛
            matches = load_matches(src_conn, league_code, format_type, str(s))
            print("Matches loaded: %d" % len(matches))
            
            # 自动分配轮次（为没有轮次的比赛）
            matches = auto_assign_rounds(matches, league_code)
            
            # 统计轮次分配情况
            with_rounds = sum(1 for m in matches if m.get('round_number') is not None)
            print("Matches with rounds: %d / %d" % (with_rounds, len(matches)))
            
            if not matches:
                continue
            
            # 获取已存在的match_id
            existing_ids = set(
                r[0] for r in db.query(LeagueMatch.match_id).filter(
                    LeagueMatch.league_code == league_code
                ).all()
            )
            
            # 导入比赛数据
            imported_count = 0
            for m in matches:
                if m['match_id'] not in existing_ids:
                    match = LeagueMatch(**m)
                    db.add(match)
                    existing_ids.add(m['match_id'])  # 防止同一批次内重复
                    imported_count += 1
            
            try:
                db.commit()
            except Exception as e:
                print(f"[WARN] Commit error, rolling back: {e}")
                db.rollback()
                # 逐条插入
                for m in matches:
                    if m['match_id'] not in existing_ids:
                        try:
                            match = LeagueMatch(**m)
                            db.add(match)
                            db.commit()
                            existing_ids.add(m['match_id'])
                            imported_count += 1
                        except:
                            db.rollback()
            
            total_imported += imported_count
            print(f"Imported {imported_count} matches (skipped {len(matches) - imported_count} duplicates)")
        
        print(f"\n[TOTAL] Imported {total_imported} matches")
        
        # 计算积分榜和Elo
        print("\nCalculating standings and Elo...")
        calculate_standings_and_elo(league_code, target_seasons[0] if len(target_seasons) == 1 else None)
        
        return True
        
    except Exception as e:
        print(f"[ERROR] {e}")
        db.rollback()
        return False
    finally:
        src_conn.close()
        db.close()


def calculate_standings_and_elo(league_code: str, season: str = None, use_regression: bool = True, use_ranking: bool = False):
    """
    计算并保存积分榜和Elo
    
    参数:
        league_code: 联赛代码
        season: 指定赛季（None表示所有赛季）
        use_regression: 是否使用赛季回归（向联赛平均靠拢）
        use_ranking: 是否使用排名调整
    """
    db = SessionLocal()
    
    try:
        # 获取赛季列表
        if season:
            seasons = [season]
        else:
            seasons = [r[0] for r in db.query(LeagueMatch.season).filter(
                LeagueMatch.league_code == league_code
            ).distinct().all()]
        
        elo_calc = EloCalculator()
        enhanced_elo_calc = get_elo_calculator()
        standings_calc = StandingsCalculator()
        transition_service = get_transition_service()
        
        for idx, s in enumerate(seasons):
            print(f"  Processing {s}...")
            
            # 处理赛季过渡（第一赛季之后）
            if idx > 0 and use_regression:
                prev_season = seasons[idx - 1]
                print(f"    Applying season transition {prev_season} -> {s}...")
                
                # 清除旧过渡记录
                db.query(TeamEloSeasonTransition).filter(
                    TeamEloSeasonTransition.league_code == league_code,
                    TeamEloSeasonTransition.to_season == s
                ).delete()
                
                # 获取上赛季末Elo
                last_season_elo = {}
                last_elo_records = db.query(TeamEloRound).filter(
                    TeamEloRound.league_code == league_code,
                    TeamEloRound.season == prev_season,
                    TeamEloRound.round_number == db.query(TeamEloRound.round_number).filter(
                        TeamEloRound.league_code == league_code,
                        TeamEloRound.season == prev_season
                    ).order_by(TeamEloRound.round_number.desc()).limit(1).scalar_subquery()
                ).all()
                for rec in last_elo_records:
                    last_season_elo[rec.team_name] = rec.elo
                
                # 计算联赛平均Elo
                league_avg_elo = sum(last_season_elo.values()) / len(last_season_elo) if last_season_elo else 1500.0
                
                # 获取本赛季球队
                current_teams = set(
                    r[0] for r in db.query(LeagueMatch.home_team).filter(
                        LeagueMatch.league_code == league_code,
                        LeagueMatch.season == s
                    ).union(
                        db.query(LeagueMatch.away_team).filter(
                            LeagueMatch.league_code == league_code,
                            LeagueMatch.season == s
                        )
                    ).distinct().all()
                )
                prev_teams = set(last_season_elo.keys())
                
                # 继续参赛球队：应用回归（向固定锚点1500回归）
                continued_teams = current_teams & prev_teams
                for team in continued_teams:
                    old_elo = last_season_elo.get(team, 1500.0)
                    new_elo = enhanced_elo_calc.apply_season_regression(old_elo)
                    
                    # 记录过渡
                    transition = TeamEloSeasonTransition(
                        league_code=league_code,
                        from_season=prev_season,
                        to_season=s,
                        team_name=team,
                        old_elo=old_elo,
                        new_elo=new_elo,
                        adjustment_reason='continued'
                    )
                    db.add(transition)
                
                # 新加入球队：使用初始值，向1500回归
                new_teams = current_teams - prev_teams
                for team in new_teams:
                    new_elo = enhanced_elo_calc.apply_season_regression(1500.0, 0.8)
                    transition = TeamEloSeasonTransition(
                        league_code=league_code,
                        from_season=prev_season,
                        to_season=s,
                        team_name=team,
                        old_elo=1500.0,
                        new_elo=new_elo,
                        adjustment_reason='new_team'
                    )
                    db.add(transition)
                
                db.commit()
                print(f"    Season transition complete: {len(continued_teams)} continued, {len(new_teams)} new teams")
            
            # 获取该赛季所有比赛
            matches = db.query(LeagueMatch).filter(
                LeagueMatch.league_code == league_code,
                LeagueMatch.season == str(s),
                LeagueMatch.status == 'finished'
            ).order_by(LeagueMatch.match_date).all()
            
            if not matches:
                continue
            
            # 获取该赛季参赛的所有球队（用于控制快照写入）
            season_teams = set()
            for m in matches:
                season_teams.add(m.home_team)
                season_teams.add(m.away_team)
            
            # 按轮次分组
            round_matches = {}
            for m in matches:
                round_num = m.round_number if m.round_number else 1
                if round_num not in round_matches:
                    round_matches[round_num] = []
                round_matches[round_num].append(m)
            
            # 获取已存在的Elo（优先使用过渡后的Elo）
            current_elo = {}
            
            # 1. 先获取过渡后的Elo
            if idx > 0 and use_regression:
                transition_records = db.query(TeamEloSeasonTransition).filter(
                    TeamEloSeasonTransition.league_code == league_code,
                    TeamEloSeasonTransition.to_season == s
                ).all()
                for rec in transition_records:
                    current_elo[rec.team_name] = rec.new_elo
            
            # 2. 再获取已存在的Elo（用于补充）
            elo_records = db.query(TeamEloCurrent).filter(
                TeamEloCurrent.league_code == league_code
            ).all()
            for e in elo_records:
                if e.team_name not in current_elo:
                    current_elo[e.team_name] = e.elo_rating
            
            # 处理每一轮
            for round_num in sorted(round_matches.keys()):
                round_m = round_matches[round_num]
                
                # 更新Elo
                for m in round_m:
                    home_elo = current_elo.get(m.home_team, 1500.0)
                    away_elo = current_elo.get(m.away_team, 1500.0)
                    
                    delta_home, delta_away = elo_calc.calculate_elo_change(
                        home_elo, away_elo, m.home_score, m.away_score
                    )
                    
                    current_elo[m.home_team] = home_elo + delta_home
                    current_elo[m.away_team] = away_elo + delta_away
                
                # 保存Elo快照（只保存本赛季参赛球队）
                for team_name in season_teams:
                    if team_name in current_elo:
                        elo_round = TeamEloRound(
                            league_code=league_code,
                            season=str(s),
                            round_number=round_num,
                            team_name=team_name,
                            elo=current_elo[team_name]
                        )
                        db.add(elo_round)
                
                # 计算积分榜 - 累积之前轮次的统计
                stats = {}
                
                # 获取上一轮的数据作为基础（如果有）
                if round_num > 1:
                    prev_stats = db.query(TeamSeasonStats).filter(
                        TeamSeasonStats.league_code == league_code,
                        TeamSeasonStats.season == str(s),
                        TeamSeasonStats.round_number == round_num - 1
                    ).all()
                    for ps in prev_stats:
                        stats[ps.team_name] = standings_calc.init_team_stats()
                        stats[ps.team_name]['played'] = ps.played
                        stats[ps.team_name]['wins'] = ps.wins
                        stats[ps.team_name]['draws'] = ps.draws
                        stats[ps.team_name]['losses'] = ps.losses
                        stats[ps.team_name]['goals_for'] = ps.goals_for
                        stats[ps.team_name]['goals_against'] = ps.goals_against
                        stats[ps.team_name]['goal_diff'] = ps.goal_diff
                        stats[ps.team_name]['points'] = ps.points
                        # 初始化主客场统计
                        stats[ps.team_name]['home_played'] = 0
                        stats[ps.team_name]['home_wins'] = 0
                        stats[ps.team_name]['home_draws'] = 0
                        stats[ps.team_name]['home_losses'] = 0
                        stats[ps.team_name]['home_goals_for'] = 0
                        stats[ps.team_name]['home_goals_against'] = 0
                        stats[ps.team_name]['away_played'] = 0
                        stats[ps.team_name]['away_wins'] = 0
                        stats[ps.team_name]['away_draws'] = 0
                        stats[ps.team_name]['away_losses'] = 0
                        stats[ps.team_name]['away_goals_for'] = 0
                        stats[ps.team_name]['away_goals_against'] = 0
                
                # 确保当前轮参赛球队都在stats中
                for m in round_m:
                    for team in [m.home_team, m.away_team]:
                        if team not in stats:
                            stats[team] = standings_calc.init_team_stats()
                
                # 更新当前轮的比赛统计
                for m in round_m:
                    is_home_win = m.home_score > m.away_score
                    is_draw = m.home_score == m.away_score
                    is_away_win = m.home_score < m.away_score
                    
                    standings_calc.update_stats(stats[m.home_team], m.home_team, True, m.home_score, m.away_score)
                    standings_calc.update_stats(stats[m.away_team], m.away_team, False, m.away_score, m.home_score)
                    
                    if is_home_win:
                        stats[m.home_team]['points'] += 3
                    elif is_draw:
                        stats[m.home_team]['points'] += 1
                        stats[m.away_team]['points'] += 1
                    elif is_away_win:
                        stats[m.away_team]['points'] += 3
                
                # 排序并保存
                sorted_teams = standings_calc.sort_teams(stats)
                for pos, (team_name, team_stats) in enumerate(sorted_teams, 1):
                    standings = TeamSeasonStats(
                        league_code=league_code,
                        season=str(s),
                        round_number=round_num,
                        team_name=team_name,
                        position=pos,
                        played=team_stats['played'],
                        wins=team_stats['wins'],
                        draws=team_stats['draws'],
                        losses=team_stats['losses'],
                        goals_for=team_stats['goals_for'],
                        goals_against=team_stats['goals_against'],
                        goal_diff=team_stats['goal_diff'],
                        points=team_stats['points'],
                        elo_rating=current_elo.get(team_name, 1500.0)
                    )
                    db.add(standings)
                
                db.commit()
            
            # 更新当前Elo
            for team_name, elo in current_elo.items():
                existing = db.query(TeamEloCurrent).filter(
                    TeamEloCurrent.league_code == league_code,
                    TeamEloCurrent.team_name == team_name
                ).first()
                
                if existing:
                    existing.elo_rating = elo
                else:
                    db.add(TeamEloCurrent(
                        league_code=league_code,
                        team_name=team_name,
                        elo_rating=elo
                    ))
            db.commit()
            
            print(f"    Done!")
        
    finally:
        db.close()


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python import_league.py <LEAGUE_CODE> [SEASON]")
        print("\nAvailable leagues:")
        for code, config in LEAGUE_CONFIGS.items():
            print("  %s: %s" % (code, config['name']))
        print("\nExample:")
        print("  python import_league.py K1")      # 导入K联赛所有历史
        print("  python import_league.py EPL all")   # 导入所有赛季
        print("  python import_league.py EPL 2024-2025")  # 导入指定赛季
        print()
        print("Special:")
        print("  python import_league.py ALL")    # 导入所有联赛
        sys.exit(1)
    
    league_code = sys.argv[1]
    season = sys.argv[2] if len(sys.argv) > 2 else 'all'
    
    if league_code == 'ALL':
        # 导入所有联赛
        for code, config in LEAGUE_CONFIGS.items():
            print("\n" + "="*60)
            print("Importing all seasons for %s..." % code)
            import_league(code, 'all', clear_existing=False)
    else:
        import_league(league_code, season if season != 'all' else None, clear_existing=False)
