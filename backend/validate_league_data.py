# -*- coding: utf-8 -*-
"""
联赛数据验证脚本
用于验证所有联赛的数据是否符合开发标准
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal
from app.standards import DataValidator, group_rounds
from sqlalchemy import text


def validate_league(league_code: str, season: str = None):
    """验证单个联赛的数据"""
    db = SessionLocal()
    
    try:
        print("\n" + "="*60)
        print("Validate League: %s %s" % (league_code, season if season else "All Seasons"))
        print("="*60)
        
        if season:
            # 验证单个赛季
            validator = DataValidator(db, league_code, season)
            result = validator.verify_all()
            
            print("\nSeason: %s" % result['season'])
            print("\n1. Standings Rounds:")
            print("   Match Rounds: %d" % result['standings']['match_rounds'])
            print("   Stats Rounds: %d" % result['standings']['stats_rounds'])
            status = "[OK]" if result['standings']['passed'] else "[FAIL]"
            print("   Status: %s" % status)
            print("   Message: %s" % result['standings']['message'])
            
            print("\n2. Elo Snapshots:")
            print("   Match Rounds: %d" % result['elo']['match_rounds'])
            print("   Elo Rounds: %d" % result['elo']['elo_rounds'])
            status = "[OK]" if result['elo']['passed'] else "[FAIL]"
            print("   Status: %s" % status)
            print("   Message: %s" % result['elo']['message'])
            
            print("\n3. Initial Elo (Round 1):")
            print("   Teams with Initial Elo: %d" % result['initial_elo']['initial_elo_count'])
            status = "[OK]" if result['initial_elo']['passed'] else "[NOTE]"
            print("   Status: %s" % status)
            print("   Message: %s" % result['initial_elo']['message'])
            
            status = "[PASS]" if result['overall_passed'] else "[FAIL]"
            print("\nOverall: %s" % status)
            
            return result
        else:
            # 验证所有赛季
            seasons = db.execute(text("""
                SELECT DISTINCT season 
                FROM league_match 
                WHERE league_code = :code 
                ORDER BY season DESC
            """), {'code': league_code}).fetchall()
            
            results = []
            for (season,) in seasons:
                validator = DataValidator(db, league_code, season)
                result = validator.verify_all()
                results.append(result)
                
                status = "[OK]" if result['overall_passed'] else "[FAIL]"
                print("  %s %s: Stats=%d rounds, Elo=%d rounds" % (
                    status, season, 
                    result['standings']['stats_rounds'],
                    result['elo']['elo_rounds']
                ))
            
            passed = sum(1 for r in results if r['overall_passed'])
            print("\nTotal: %d/%d seasons passed" % (passed, len(results)))
            
            return results
            
    finally:
        db.close()


def validate_all_leagues():
    """验证所有联赛"""
    db = SessionLocal()
    
    try:
        print("\n" + "="*60)
        print("Validate All Leagues Data")
        print("="*60)
        
        leagues = db.execute(text("""
            SELECT DISTINCT league_code 
            FROM league_match 
            ORDER BY league_code
        """)).fetchall()
        
        all_results = {}
        for (league_code,) in leagues:
            validator = DataValidator(db, league_code, None)
            results = validate_league(league_code)
            all_results[league_code] = results
        
        print("\n" + "="*60)
        print("Summary Report")
        print("="*60)
        
        for league_code, results in all_results.items():
            if isinstance(results, list):
                passed = sum(1 for r in results if r['overall_passed'])
                total = len(results)
                status = "[OK]" if passed == total else "[WARN]"
                print("  %s %s: %d/%d seasons passed" % (status, league_code, passed, total))
            else:
                status = "[OK]" if results['overall_passed'] else "[FAIL]"
                print("  %s %s: %s" % (status, league_code, "passed" if results['overall_passed'] else "failed"))
        
    finally:
        db.close()


def check_round_numbers(league_code: str, season: str):
    """检查轮次编号是否正确"""
    db = SessionLocal()
    
    try:
        print("\nRound Number Check: %s %s" % (league_code, season))
        print("-"*60)
        
        # 获取比赛中的轮次
        rounds = db.execute(text("""
            SELECT DISTINCT round_number, round_name
            FROM league_match 
            WHERE league_code = :code AND season = :season
            ORDER BY round_number
        """), {'code': league_code, 'season': season}).fetchall()
        
        from app.standards import get_round_type, get_round_display_name
        
        print("%-8s %-25s %-15s %s" % ("No.", "Round Name", "Type", "Display"))
        print("-"*60)
        
        for round_num, round_name in rounds:
            round_type = get_round_type(round_num)
            display_name = get_round_display_name(round_num, round_name)
            print("%-8s %-25s %-15s %s" % (round_num, round_name, round_type, display_name))
        
        # 分组统计
        grouped = group_rounds([
            {'round_number': r[0], 'round_name': r[1]} 
            for r in rounds
        ])
        
        print("\nGrouped Statistics:")
        if grouped['regular']:
            print("  Regular: %d rounds" % len(grouped['regular']))
        if grouped['champion']:
            print("  Champion: %d rounds" % len(grouped['champion']))
        if grouped['relegation']:
            print("  Relegation: %d rounds" % len(grouped['relegation']))
        if grouped['promotion']:
            print("  Promotion: %d rounds" % len(grouped['promotion']))
        if grouped['other']:
            print("  Other: %d rounds" % len(grouped['other']))
        
    finally:
        db.close()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Validate League Data')
    parser.add_argument('league', nargs='?', help='League code (e.g. K1, ERE)')
    parser.add_argument('-s', '--season', help='Season (e.g. 2025)')
    parser.add_argument('-a', '--all', action='store_true', help='Validate all leagues')
    parser.add_argument('-c', '--check-rounds', action='store_true', help='Check round numbers')
    
    args = parser.parse_args()
    
    if args.all:
        validate_all_leagues()
    elif args.league:
        if args.check_rounds and args.season:
            check_round_numbers(args.league, args.season)
        else:
            validate_league(args.league, args.season)
    else:
        parser.print_help()
        print("\nExamples:")
        print("  python validate_league_data.py K1                    # Validate K1 all seasons")
        print("  python validate_league_data.py K1 -s 2025           # Validate K1 2025")
        print("  python validate_league_data.py K1 -s 2025 -c        # Check round numbers")
        print("  python validate_league_data.py -a                    # Validate all leagues")
