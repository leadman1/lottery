# -*- coding: utf-8 -*-
"""重新计算K联赛积分榜（包含所有轮次）- 调试版"""
import os
import sys
import re
from datetime import datetime
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models.league_data_models import LeagueMatch, TeamSeasonStats
from sqlalchemy import text

def extract_round_number(round_name):
    """从轮次名称提取数字，返回唯一标识符"""
    if not round_name:
        return None
    
    # 只匹配 "第X轮" 格式（不是附加赛）
    match = re.match(r'^第(\d+)轮$', str(round_name))
    if match:
        return int(match.group(1))
    
    # 季后赛格式: 保级附加赛1轮, 争冠附加赛1轮, 冠亚军决赛1轮
    playoff_match = re.match(r'^(.+?)(\d+)轮$', str(round_name))
    if playoff_match:
        prefix = playoff_match.group(1)
        num = int(playoff_match.group(2))
        if '冠亚军决赛' in prefix:
            return 300 + num
        elif '争冠附加赛' in prefix:
            return 250 + num
        elif '保级附加赛' in prefix:
            return 200 + num
    
    return None

def calculate_standings_by_round(league_code: str):
    """计算每轮积分榜（包含所有比赛）"""
    db = SessionLocal()
    
    try:
        print(f"开始计算 {league_code} 联赛积分榜...")
        
        # 清空该联赛的积分榜数据
        db.query(TeamSeasonStats).filter(
            TeamSeasonStats.league_code == league_code
        ).delete()
        db.commit()
        
        # 获取所有赛季
        seasons_data = db.execute(text(
            f"SELECT DISTINCT season FROM league_match WHERE league_code='{league_code}' ORDER BY season"
        )).fetchall()
        seasons = [s[0] for s in seasons_data]
        
        # 只处理2025赛季进行调试
        seasons = ['2025']
        
        for season in seasons:
            print(f"\n处理赛季: {season}")
            
            # 获取该赛季所有已完成比赛
            all_matches = db.query(LeagueMatch).filter(
                LeagueMatch.league_code == league_code,
                LeagueMatch.season == season,
                LeagueMatch.status == 'finished',
                LeagueMatch.home_score.isnot(None)
            ).order_by(
                LeagueMatch.round_name,
                LeagueMatch.match_date
            ).all()
            
            print(f"总比赛数: {len(all_matches)}")
            
            # 按轮次分组（只处理有有效轮次编号的比赛）
            rounds_data = {}
            unmatched = []
            
            for match in all_matches:
                round_name = match.round_name or ''
                round_num = extract_round_number(round_name)
                
                if round_num is not None:
                    if round_num not in rounds_data:
                        rounds_data[round_num] = {
                            'matches': [],
                            'display_name': round_name
                        }
                    rounds_data[round_num]['matches'].append(match)
                else:
                    unmatched.append(round_name)
            
            print(f"匹配到的轮次数: {len(rounds_data)}")
            print(f"未匹配的轮次: {set(unmatched)}")
            
            # 按轮次数字排序
            sorted_rounds = sorted(rounds_data.keys())
            print(f"轮次列表: {sorted_rounds}")
            
    except Exception as e:
        print(f"失败: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    calculate_standings_by_round("K1")
