# -*- coding: utf-8 -*-
"""
通用联赛数据导入API
"""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import sqlite3
import openpyxl
import json
import os
import sys
from datetime import datetime
from io import BytesIO

sys.stdout.reconfigure(encoding='utf-8')

router = APIRouter(prefix="/import", tags=["数据导入"])

# ==================== 数据模型 ====================

class ColumnMapping(BaseModel):
    """列映射配置"""
    excel_column: str  # Excel表头名称
    db_field: str      # 数据库字段名

class ImportConfig(BaseModel):
    """导入配置"""
    league_code: str
    league_name: str
    mappings: List[ColumnMapping]

# ==================== 通用表头映射 ====================

# 默认中文表头到数据库字段的映射
DEFAULT_MAPPINGS = {
    "赛季": "season",
    "轮次": "round_number",
    "比赛日期": "match_date",
    "开赛时间": "start_time",
    "主队": "home_team",
    "客队": "away_team",
    "主队(英)": "home_team_en",
    "客队(英)": "away_team_en",
    "全场比分": "full_score",
    "半场比分": "half_score",
    "澳初_盘口": "ah_initial_handicap",
    "澳初_上盘水": "ah_initial_home_odds",
    "澳初_下盘水": "ah_initial_away_odds",
    "澳终_盘口": "ah_final_handicap",
    "澳终_上盘水": "ah_final_home_odds",
    "澳终_下盘水": "ah_final_away_odds",
    "亚盘来源": "ah_source",
    "欧赔_公司": "euro_company",
    "欧初_胜": "euro_initial_home",
    "欧初_平": "euro_initial_draw",
    "欧初_负": "euro_initial_away",
    "欧终_胜": "euro_final_home",
    "欧终_平": "euro_final_draw",
    "欧终_负": "euro_final_away",
}

# 盘口转换映射
HANDICAP_MAP = {
    "平手": 0, "平": 0,
    "让平手": 0,
    "平/半球": 0.25, "平半": 0.25,
    "让平/半球": 0.25,
    "半球": 0.5, "半": 0.5,
    "让半球": 0.5,
    "半球/一球": 0.75, "半一": 0.75, "半球/一球": 0.75,
    "让半球/一球": 0.75,
    "一球": 1, "一": 1,
    "让一球": 1,
    "一球/球半": 1.25, "一球/球半": 1.25,
    "球半": 1.5, "球半": 1.5,
    "让球半": 1.5,
    "球半/两球": 1.75,
    "两球": 2, "二球": 2,
    "让两球": 2,
}

# ==================== API接口 ====================

@router.get("/preview/{league_code}")
async def get_import_config(league_code: str):
    """获取指定联赛的导入配置模板"""
    return {
        "code": 0,
        "data": {
            "league_code": league_code,
            "required_columns": list(DEFAULT_MAPPINGS.keys()),
            "default_mappings": DEFAULT_MAPPINGS,
            "handicap_options": list(HANDICAP_MAP.keys()),
        }
    }

@router.post("/parse")
async def parse_excel(file: UploadFile = File(...)):
    """解析Excel文件，返回表头和预览数据"""
    try:
        # 读取文件
        contents = await file.read()
        wb = openpyxl.load_workbook(BytesIO(contents))
        ws = wb.active
        
        # 获取表头
        headers = []
        for col in range(1, ws.max_column + 1):
            val = ws.cell(1, col).value
            if val:
                headers.append(str(val).strip())
            else:
                headers.append(f"列{col}")
        
        # 获取预览数据（前5行）
        preview = []
        for row in range(2, min(ws.max_row + 1, 7)):
            row_data = {}
            for col, header in enumerate(headers, 1):
                row_data[header] = ws.cell(row, col).value
            preview.append(row_data)
        
        wb.close()
        
        # 检测可能的映射
        detected_mappings = {}
        for header in headers:
            if header in DEFAULT_MAPPINGS:
                detected_mappings[header] = DEFAULT_MAPPINGS[header]
        
        return {
            "code": 0,
            "data": {
                "sheet_name": ws.title,
                "total_rows": ws.max_row - 1,
                "total_columns": ws.max_column,
                "headers": headers,
                "preview": preview,
                "detected_mappings": detected_mappings,
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/execute")
async def execute_import(
    file: UploadFile = File(...),
    league_code: str = Form(...),
    league_name: str = Form(...),
    season_field: str = Form(...),      # 赛季对应哪一列
    round_field: str = Form(...),        # 轮次对应哪一列
    date_field: str = Form(...),         # 比赛日期对应哪一列
    home_field: str = Form(...),         # 主队对应哪一列
    away_field: str = Form(...),         # 客队对应哪一列
    score_field: str = Form(None),       # 比分对应哪一列（可选）
    half_score_field: str = Form(None),  # 半场比分对应哪一列（可选）
    ah_initial_hc: str = Form(None),    # 亚盘初盘口对应哪一列
    ah_initial_home: str = Form(None),  # 亚盘初盘主队赔率
    ah_initial_away: str = Form(None),  # 亚盘初盘客队赔率
    ah_final_hc: str = Form(None),      # 亚盘终盘口
    ah_final_home: str = Form(None),    # 亚盘终盘主队赔率
    ah_final_away: str = Form(None),    # 亚盘终盘客队赔率
    euro_company: str = Form(None),      # 欧赔公司
    euro_initial_home: str = Form(None), # 欧赔初赔主胜
    euro_initial_draw: str = Form(None), # 欧赔初赔平局
    euro_initial_away: str = Form(None),# 欧赔初赔客胜
    euro_final_home: str = Form(None),   # 欧赔终赔主胜
    euro_final_draw: str = Form(None),   # 欧赔终赔平局
    euro_final_away: str = Form(None),   # 欧赔终赔客胜
):
    """执行数据导入"""
    try:
        # 读取文件
        contents = await file.read()
        wb = openpyxl.load_workbook(BytesIO(contents))
        ws = wb.active
        
        # 获取表头
        headers = []
        for col in range(1, ws.max_column + 1):
            val = ws.cell(1, col).value
            headers.append(str(val).strip() if val else f"列{col}")
        
        # 构建列索引映射
        col_index = {h: i for i, h in enumerate(headers)}
        
        def get_val(header: str, row: int):
            """获取单元格值"""
            if header not in col_index:
                return None
            return ws.cell(row, col_index[header] + 1).value
        
        def parse_round(val) -> str:
            """直接返回Excel原始轮次值"""
            if val is None:
                return '1'
            return str(val).strip()
        
        def parse_score(val) -> tuple:
            """解析比分为 (主队得分, 客队得分)"""
            if val is None:
                return (None, None)
            val_str = str(val).strip()
            if '-' in val_str:
                parts = val_str.split('-')
                try:
                    return (int(parts[0]), int(parts[1]))
                except:
                    return (None, None)
            return (None, None)
        
        def parse_handicap(val) -> float:
            """解析盘口为数值"""
            if val is None:
                return 0
            val_str = str(val).strip()
            return HANDICAP_MAP.get(val_str, 0)
        
        def parse_odds(val) -> float:
            """解析赔率为浮点数"""
            if val is None:
                return None
            try:
                return float(val)
            except:
                return None
        
        # 导入数据
        DB_PATH = 'football_prediction_v2.db'
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        imported = 0
        errors = []
        
        for row_num in range(2, ws.max_row + 1):
            try:
                # 基本信息
                season = get_val(season_field, row_num)
                if season is None:
                    continue
                season = str(season).strip()
                
                round_num = parse_round(get_val(round_field, row_num))
                match_date = get_val(date_field, row_num)
                home_team = get_val(home_field, row_num)
                away_team = get_val(away_field, row_num)
                
                if not home_team or not away_team:
                    continue
                
                # 比分
                home_score, away_score = parse_score(get_val(score_field, row_num))
                home_half, away_half = parse_score(get_val(half_score_field, row_num))
                
                # 亚盘
                ah_initial_hc_val = parse_handicap(get_val(ah_initial_hc, row_num)) if ah_initial_hc else 0
                ah_initial_home_val = parse_odds(get_val(ah_initial_home, row_num)) if ah_initial_home else None
                ah_initial_away_val = parse_odds(get_val(ah_initial_away, row_num)) if ah_initial_away else None
                ah_final_hc_val = parse_handicap(get_val(ah_final_hc, row_num)) if ah_final_hc else 0
                ah_final_home_val = parse_odds(get_val(ah_final_home, row_num)) if ah_final_home else None
                ah_final_away_val = parse_odds(get_val(ah_final_away, row_num)) if ah_final_away else None
                
                # 欧赔
                euro_company_val = get_val(euro_company, row_num) if euro_company else None
                euro_initial_home_val = parse_odds(get_val(euro_initial_home, row_num)) if euro_initial_home else None
                euro_initial_draw_val = parse_odds(get_val(euro_initial_draw, row_num)) if euro_initial_draw else None
                euro_initial_away_val = parse_odds(get_val(euro_initial_away, row_num)) if euro_initial_away else None
                euro_final_home_val = parse_odds(get_val(euro_final_home, row_num)) if euro_final_home else None
                euro_final_draw_val = parse_odds(get_val(euro_final_draw, row_num)) if euro_final_draw else None
                euro_final_away_val = parse_odds(get_val(euro_final_away, row_num)) if euro_final_away else None
                
                # 获取原始轮次值
                round_raw = get_val(round_field, row_num)
                round_num = parse_round(round_raw)  # 保留原始字符串
                
                # 插入数据库
                c.execute("""
                    INSERT INTO history_kleague (
                        league_code, season, round_number, round_name, match_date,
                        home_team, away_team, 
                        home_score, away_score, half_score,
                        ah_initial_handicap, ah_initial_home_odds, ah_initial_away_odds,
                        ah_final_handicap, ah_final_home_odds, ah_final_away_odds,
                        euro_company, euro_initial_home, euro_initial_draw, euro_initial_away,
                        euro_final_home, euro_final_draw, euro_final_away
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    league_code, season, round_num, str(round_raw).strip() if round_raw else None, match_date,
                    home_team, away_team,
                    home_score, away_score, 
                    f"{home_half}-{away_half}" if home_half else None,
                    ah_initial_hc_val, ah_initial_home_val, ah_initial_away_val,
                    ah_final_hc_val, ah_final_home_val, ah_final_away_val,
                    euro_company_val, 
                    euro_initial_home_val, euro_initial_draw_val, euro_initial_away_val,
                    euro_final_home_val, euro_final_draw_val, euro_final_away_val
                ))
                
                imported += 1
                
            except Exception as e:
                errors.append(f"第{row_num}行: {str(e)}")
        
        conn.commit()
        
        # ========== 同步数据到其他表 ==========
        # 1. 创建赛季记录
        c.execute("""
            INSERT OR IGNORE INTO league_season (league_code, season, is_current)
            SELECT DISTINCT league_code, season, 0 FROM history_kleague WHERE league_code=?
        """, (league_code,))
        
        # 2. 同步到 league_match 表 (只同步league_match表有的字段)
        c.execute("""
            INSERT OR REPLACE INTO league_match (
                match_id, league_code, season, round_number, round_name,
                home_team, away_team, home_score, away_score,
                match_date, status, created_at
            )
            SELECT 
                'K1_' || id,
                league_code, season, round_number, round_name,
                home_team, away_team, home_score, away_score,
                match_date, CASE WHEN home_score IS NOT NULL THEN 'FINISHED' ELSE 'SCHEDULED' END,
                datetime('now')
            FROM history_kleague WHERE league_code=?
        """, (league_code,))
        
        conn.commit()
        
        # 更新联赛配置
        c.execute("""
            INSERT OR REPLACE INTO league_configs (league_code, league_name, updated_at)
            VALUES (?, ?, datetime('now'))
        """, (league_code, league_name))
        conn.commit()
        
        conn.close()
        wb.close()
        
        return {
            "code": 0,
            "data": {
                "imported": imported,
                "errors": errors[:10],  # 只返回前10个错误
                "total_errors": len(errors)
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/status/{league_code}")
async def get_import_status(league_code: str):
    """获取联赛导入状态"""
    try:
        conn = sqlite3.connect('football_prediction_v2.db')
        c = conn.cursor()
        
        # 比赛数量
        c.execute("SELECT COUNT(*) FROM history_kleague WHERE league_code=?", (league_code,))
        match_count = c.fetchone()[0]
        
        # 赛季列表
        c.execute("SELECT DISTINCT season FROM history_kleague WHERE league_code=? ORDER BY season", (league_code,))
        seasons = [r[0] for r in c.fetchall()]
        
        # 球队列表
        c.execute("""
            SELECT DISTINCT home_team FROM history_kleague WHERE league_code=?
            UNION
            SELECT DISTINCT away_team FROM history_kleague WHERE league_code=?
        """, (league_code, league_code))
        teams = [r[0] for r in c.fetchall()]
        
        conn.close()
        
        return {
            "code": 0,
            "data": {
                "league_code": league_code,
                "match_count": match_count,
                "seasons": seasons,
                "team_count": len(teams),
                "teams": sorted(teams)
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/calculate_elo/{league_code}")
async def calculate_elo(league_code: str):
    """计算指定联赛的ELO"""
    try:
        DB_PATH = 'football_prediction_v2.db'
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        # 清空该联赛的ELO数据
        c.execute("DELETE FROM team_elo_round WHERE league_code=?", (league_code,))
        
        # 获取所有比赛，按赛季和日期排序
        c.execute("""
            SELECT id, season, round_number, match_date, home_team, away_team,
                   home_score, away_score
            FROM history_kleague 
            WHERE league_code=? AND home_score IS NOT NULL
            ORDER BY season, match_date, round_number
        """, (league_code,))
        
        matches = c.fetchall()
        
        K_FACTOR = 32
        HOME_ADVANTAGE = 50
        team_elo = {}
        
        for match in matches:
            match_id, season, round_num, match_date, home_team, away_team, home_score, away_score = match
            
            # 获取当前ELO
            key_home = (home_team, season)
            key_away = (away_team, season)
            
            if key_home not in team_elo:
                team_elo[key_home] = 1500
            if key_away not in team_elo:
                team_elo[key_away] = 1500
            
            home_elo_before = team_elo[key_home]
            away_elo_before = team_elo[key_away]
            
            # 主场优势
            home_elo_adjusted = home_elo_before + HOME_ADVANTAGE
            
            # 期望胜率
            expected_home = 1 / (1 + 10 ** ((away_elo_before - home_elo_adjusted) / 400))
            
            # 实际结果
            if home_score > away_score:
                actual_home = 1
            elif home_score < away_score:
                actual_home = 0
            else:
                actual_home = 0.5
            
            # ELO变化
            change = K_FACTOR * (actual_home - expected_home)
            home_elo_after = home_elo_before + change
            away_elo_after = away_elo_before - change
            
            # 更新history_kleague表
            c.execute("""
                UPDATE history_kleague 
                SET home_elo_before=?, away_elo_before=?, home_elo_after=?, away_elo_after=?,
                    elo_change_home=?, elo_change_away=?
                WHERE id=?
            """, (home_elo_before, away_elo_before, home_elo_after, away_elo_after,
                  change, -change, match_id))
            
            # 插入team_elo_round
            c.execute("""
                INSERT INTO team_elo_round (league_code, season, round_number, round_name,
                                            match_date, team_name, elo)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (league_code, season, round_num, None, match_date, home_team, home_elo_after))
            
            c.execute("""
                INSERT INTO team_elo_round (league_code, season, round_number, round_name,
                                            match_date, team_name, elo)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (league_code, season, round_num, None, match_date, away_team, away_elo_after))
            
            # 更新内存
            team_elo[key_home] = home_elo_after
            team_elo[key_away] = away_elo_after
        
        conn.commit()
        
        # 更新team_season_stats
        seasons = list(set([m[1] for m in matches]))
        for season in seasons:
            # 计算每支球队的赛季统计
            c.execute("""
                SELECT home_team, 
                       SUM(CASE WHEN home_score > away_score THEN 3 
                                WHEN home_score = away_score THEN 1 ELSE 0 END) as points,
                       COUNT(*) as played,
                       SUM(CASE WHEN home_score > away_score THEN 1 ELSE 0 END) as wins,
                       SUM(CASE WHEN home_score = away_score THEN 1 ELSE 0 END) as draws,
                       SUM(CASE WHEN home_score < away_score THEN 1 ELSE 0 END) as losses,
                       SUM(home_score) as goals_for,
                       SUM(away_score) as goals_against
                FROM history_kleague
                WHERE league_code=? AND season=? AND home_score IS NOT NULL
                GROUP BY home_team
            """, (league_code, season))
            home_stats = {r[0]: r[1:] for r in c.fetchall()}
            
            c.execute("""
                SELECT away_team,
                       SUM(CASE WHEN away_score > home_score THEN 3 
                                WHEN away_score = home_score THEN 1 ELSE 0 END) as points,
                       COUNT(*) as played,
                       SUM(CASE WHEN away_score > home_score THEN 1 ELSE 0 END) as wins,
                       SUM(CASE WHEN away_score = home_score THEN 1 ELSE 0 END) as draws,
                       SUM(CASE WHEN away_score < home_score THEN 1 ELSE 0 END) as losses,
                       SUM(away_score) as goals_for,
                       SUM(home_score) as goals_against
                FROM history_kleague
                WHERE league_code=? AND season=? AND home_score IS NOT NULL
                GROUP BY away_team
            """, (league_code, season))
            away_stats = {r[0]: r[1:] for r in c.fetchall()}
            
            # 合并统计
            all_teams = set(list(home_stats.keys()) + list(away_stats.keys()))
            for team in all_teams:
                h = home_stats.get(team, (0, 0, 0, 0, 0, 0, 0))
                a = away_stats.get(team, (0, 0, 0, 0, 0, 0, 0))
                
                total_points = h[0] + a[0]
                total_played = h[1] + a[1]
                total_wins = h[2] + a[2]
                total_draws = h[3] + a[3]
                total_losses = h[4] + a[4]
                total_gf = h[5] + a[5]
                total_ga = h[6] + a[6]
                
                # 获取最新ELO
                c.execute("""
                    SELECT elo FROM team_elo_round
                    WHERE league_code=? AND season=? AND team_name=?
                    ORDER BY round_number DESC LIMIT 1
                """, (league_code, season, team))
                elo_row = c.fetchone()
                elo_rating = elo_row[0] if elo_row else 1500
                
                # 插入/更新
                c.execute("""
                    INSERT OR REPLACE INTO team_season_stats (
                        league_code, season, team_name, points, played, wins, draws, losses,
                        goals_for, goals_against, goal_diff, elo_rating
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (league_code, season, team, total_points, total_played, 
                      total_wins, total_draws, total_losses,
                      total_gf, total_ga, total_gf - total_ga, elo_rating))
        
        conn.commit()
        conn.close()
        
        return {
            "code": 0,
            "data": {
                "matches_processed": len(matches),
                "teams_count": len(team_elo)
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/clear/{league_code}")
async def clear_league_data(league_code: str):
    """清空指定联赛所有数据"""
    try:
        DB_PATH = 'football_prediction_v2.db'
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        tables_to_clear = [
            'history_kleague',
            'league_match',
            'league_elo',
            'league_elo_history',
            'team_elo_current',
            'team_elo_round',
            'team_elo_log',
            'team_season_stats',
            'teams_mapping',
        ]
        
        deleted = {}
        for table in tables_to_clear:
            try:
                if table == 'history_kleague':
                    c.execute(f"DELETE FROM {table} WHERE league_code=?", (league_code,))
                else:
                    c.execute(f"DELETE FROM {table} WHERE league_code=?", (league_code,))
                deleted[table] = c.rowcount
            except:
                pass
        
        conn.commit()
        conn.close()
        
        return {
            "code": 0,
            "data": {
                "league_code": league_code,
                "deleted": deleted
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
