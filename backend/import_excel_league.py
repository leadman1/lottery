# -*- coding: utf-8 -*-
"""
统一 Excel 联赛导入基础模块 (v1.0)
=================================
读取标准 Excel 模板(赛季/轮次/比赛日期/开赛时间/主队/客队/主队(英)/客队(英)/
全场比分/半场比分/.../欧赔/竞彩)，写入 league_match，并自动计算
积分榜(team_season_stats) 与 Elo(team_elo_round)，使导入后的页面与 K 联赛
页面完全一致(同一套 /league/:leagueCode 组件)。

这是所有联赛导入的唯一"基础模块"。以后每接一个新联赛，只需在
LEAGUE_EXCEL_CONFIGS 增加一行 + 准备好同模板 Excel 即可，无需再写新脚本。

依赖(系统 Python 3.11): openpyxl
运行(必须在 backend 目录下):
    python import_excel_league.py LIST                 # 列出已配置联赛+文件是否存在
    python import_excel_league.py <LEAGUE_CODE>        # 导入该联赛所有赛季
    python import_excel_league.py <LEAGUE_CODE> 2024   # 只导指定赛季
    python import_excel_league.py ALL                 # 导入所有已配置且文件存在的联赛
    python import_excel_league.py <LEAGUE_CODE> --excel "D:/x.xlsx"  # 指定Excel路径
可选参数:
    --clear    导入前清空该联赛的 league_match/积分榜/Elo(重导时用)
    --dir DIR  指定 Excel 所在目录
"""
import sys
import os
import re
import glob
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 复用标准管线的积分榜/Elo 计算逻辑，避免重复实现
from import_league import (
    SessionLocal, LeagueSeason, LeagueMatch,
    calculate_standings_and_elo,
)

# Excel 源文件默认目录(可改; 也可用 --dir 覆盖)
EXCEL_DIR = r"c:\Users\Administrator\WorkBuddy\20260524112247"

# 联赛配置: 联赛代码 -> (中文名, Excel文件名)
# 联赛代码会直接作为前端 /league/<code> 的路由标识，请保持唯一且稳定。
LEAGUE_EXCEL_CONFIGS = {
    'BUNDESLIGA':  ('德甲',   '德甲_数据总表_2020-2027.xlsx'),
    'BUNDESLIGA2': ('德乙',   '德乙_数据总表_2020-2027.xlsx'),
    'SERIEA':      ('意甲',   '意甲_数据总表_2020-2027.xlsx'),
    'J1':          ('日职',   '日职_数据总表_2020-2027.xlsx'),
    'J2':          ('日职乙', '日职乙_数据总表_2020-2027.xlsx'),
    'NOR':         ('挪超',   '挪超_数据总表_2020-2026.xlsx'),
    'UCL':         ('欧冠',   '欧冠_数据总表_2020-2027.xlsx'),
    'UEL':         ('欧联',   '欧联_数据总表_2020-2027.xlsx'),
    'EURO':        ('欧洲杯', '欧洲杯_数据总表_2020-2024.xlsx'),
    'BEL':         ('比甲',   '比甲_数据总表_2020-2027.xlsx'),
    'KSA':         ('沙特联', '沙特联_数据总表_2020-2027.xlsx'),
    'RUS':         ('俄超',   '俄超_数据总表_2020-2027.xlsx'),
    'BRA_A':       ('巴西甲', '巴西甲_数据总表_2020-2026.xlsx'),
    'BRA_CUP':     ('巴西杯', '巴西杯_数据总表_2020-2026.xlsx'),
    'GER_CUP':     ('德国杯', '德国杯_数据总表_2020-2027.xlsx'),
    'ITA_CUP':     ('意大利杯','意大利杯_数据总表_2020-2027.xlsx'),
    'SPAIN_CUP':   ('国王杯', '国王杯_数据总表_2020-2026.xlsx'),
    'SUD_AM':      ('南俱杯', '南俱杯_数据总表_2020-2026.xlsx'),
    'ACL':         ('亚冠',   '亚冠_数据总表_2020-2026.xlsx'),
    'CLUB_WC':     ('世俱杯', '世俱杯_数据总表_2016-2025.xlsx'),
}

# Excel 标准列名(模板固定)
COL_SEASON = '赛季'
COL_ROUND = '轮次'
COL_DATE = '比赛日期'
COL_HOME = '主队'
COL_AWAY = '客队'
COL_SCORE = '全场比分'


# ----------------------------------------------------------------------------
# 解析辅助
# ----------------------------------------------------------------------------
def parse_round(val):
    """轮次: 数字 或 '第1轮' / '冠军赛第1轮' / '保级第1轮' / '附加赛第1轮'"""
    if val is None:
        return None
    s = str(val).strip()
    if s == '':
        return None
    if s.isdigit():
        return int(s)
    m = re.search(r'(\d+)', s)
    if not m:
        return None
    num = int(m.group(1))
    if '冠军' in s:
        return 100 + num
    if '保级' in s:
        return 200 + num
    if '附加' in s or '欧协' in s:
        return 300 + num
    return num


def parse_score(val):
    """全场比分: '2-1' / '2:1' -> (2, 1)；空/无效 -> (None, None)"""
    if val is None:
        return None, None
    s = str(val).strip()
    m = re.match(r'^\s*(\d+)\s*[-:]\s*(\d+)\s*$', s)
    if m:
        return int(m.group(1)), int(m.group(2))
    return None, None


def parse_date(val):
    """日期: datetime 或 '2024-08-23' -> datetime；失败 -> None"""
    if isinstance(val, datetime):
        return val
    if val is None:
        return None
    s = str(val).strip()[:10]
    for fmt in ('%Y-%m-%d', '%Y/%m/%d'):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    return None


def read_excel_matches(excel_path, league_code):
    """读取 Excel 标准模板，返回 match 字典列表(字段与 LeagueMatch 对齐)"""
    import openpyxl
    wb = openpyxl.load_workbook(excel_path, data_only=True, read_only=True)
    ws = wb.active
    headers = [c.value for c in next(ws.iter_rows(min_row=1, max_row=1))]
    idx = {h: i for i, h in enumerate(headers) if h is not None}

    def get(row, col):
        i = idx.get(col)
        if i is None or i >= len(row):
            return None
        return row[i]

    matches = []
    seen_ids = set()
    for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        season = get(row, COL_SEASON)
        home = get(row, COL_HOME)
        away = get(row, COL_AWAY)
        if not home or not away:
            continue
        if season is None:
            continue

        round_num = parse_round(get(row, COL_ROUND))
        round_name = f"第{round_num}轮" if round_num else None
        match_date = parse_date(get(row, COL_DATE))
        h_score, a_score = parse_score(get(row, COL_SCORE))

        status = 'finished' if (h_score is not None and a_score is not None) else 'scheduled'
        season_str = str(season).strip()

        # 稳定且内容相关的 match_id(同文件重导可去重)
        date_str = match_date.strftime('%Y-%m-%d') if match_date else '0000-00-00'
        base_id = f"{league_code}_{season_str}_{date_str}_{home}_{away}"
        match_id = base_id
        n = 1
        while match_id in seen_ids:
            n += 1
            match_id = f"{base_id}_{n}"
        seen_ids.add(match_id)

        matches.append({
            'match_id': match_id,
            'league_code': league_code,
            'season': season_str,
            'round_number': round_num if round_num is not None else 1,
            'round_name': round_name if round_name else '第1轮',
            'match_date': match_date,
            'home_team': str(home).strip(),
            'away_team': str(away).strip(),
            'home_score': h_score,
            'away_score': a_score,
            'status': status,
        })
    wb.close()
    return matches


# ----------------------------------------------------------------------------
# 导入主流程
# ----------------------------------------------------------------------------
def import_from_excel(league_code, league_name, excel_path,
                      season=None, clear_existing=False):
    """读取 Excel -> 写 league_match -> 自动算积分榜+Elo"""
    if not os.path.exists(excel_path):
        print(f"[ERROR] Excel 不存在: {excel_path}")
        return False

    print(f"\n{'='*60}")
    print(f"导入 {league_name} ({league_code})  <-  {os.path.basename(excel_path)}")
    print(f"{'='*60}")

    matches = read_excel_matches(excel_path, league_code)
    if not matches:
        print("[WARN] 未解析到任何比赛数据")
        return False
    print(f"从 Excel 解析到 {len(matches)} 条比赛")

    seasons = sorted({m['season'] for m in matches})
    target_seasons = [season] if season else seasons
    print(f"赛季: {seasons}")

    db = SessionLocal()
    try:
        # 确保 league_season 存在(前端下拉框依赖此表)
        existing_ls = {
            (r.league_code, r.season)
            for r in db.query(LeagueSeason).all()
        }
        for s in target_seasons:
            if (league_code, str(s)) not in existing_ls:
                db.add(LeagueSeason(
                    league_code=league_code,
                    league_name=league_name,
                    season=str(s),
                    is_current=(s == target_seasons[-1]),
                ))
        db.commit()

        # 清旧(重导时)
        if clear_existing:
            print("清空旧数据...")
            db.query(LeagueMatch).filter(
                LeagueMatch.league_code == league_code).delete()
            db.query(TeamSeasonStats).filter(
                TeamSeasonStats.league_code == league_code).delete()
            db.query(TeamEloRound).filter(
                TeamEloRound.league_code == league_code).delete()
            db.commit()

        # 去重写入 league_match
        existing_ids = {
            r[0] for r in db.query(LeagueMatch.match_id).filter(
                LeagueMatch.league_code == league_code).all()
        }
        imported = 0
        for m in matches:
            if m['match_id'] in existing_ids:
                continue
            db.add(LeagueMatch(**m))
            existing_ids.add(m['match_id'])
            imported += 1
        db.commit()
        print(f"写入 league_match: 新增 {imported} 条 "
              f"(跳过重复 {len(matches) - imported} 条)")

        # 自动计算积分榜 + Elo (与 K1 完全一致)
        print("计算积分榜与 Elo ...")
        calculate_standings_and_elo(
            league_code,
            season if season else None,
        )
        print(f"[OK] {league_name} 导入完成")
        return True

    except Exception as e:
        import traceback
        traceback.print_exc()
        db.rollback()
        return False
    finally:
        db.close()


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------
def _resolve_excel(code, name, excel_arg, dir_arg):
    if excel_arg:
        return excel_arg
    d = dir_arg or EXCEL_DIR
    fn = LEAGUE_EXCEL_CONFIGS.get(code, (None, name))[1] if code in LEAGUE_EXCEL_CONFIGS else None
    if not fn:
        # 尝试按 code 在目录里模糊找
        cands = sorted(glob.glob(os.path.join(d, f"*{code}*.xlsx")))
        if cands:
            return cands[0]
        return None
    return os.path.join(d, fn)


if __name__ == '__main__':
    args = sys.argv[1:]
    if not args or args[0].upper() == 'LIST':
        print("已配置联赛 (文件存在性检查基于 EXCEL_DIR):")
        for code, (name, fn) in LEAGUE_EXCEL_CONFIGS.items():
            p = os.path.join(EXCEL_DIR, fn)
            mark = 'OK ' if os.path.exists(p) else 'MISS'
            print(f"  [{mark}] {code:12s} {name:8s} <- {fn}")
        sys.exit(0)

    # 解析可选参数
    codes = []
    season = None
    excel_arg = None
    dir_arg = None
    clear = False
    i = 0
    while i < len(args):
        a = args[i]
        if a == '--excel':
            excel_arg = args[i + 1]; i += 2; continue
        if a == '--dir':
            dir_arg = args[i + 1]; i += 2; continue
        if a == '--clear':
            clear = True; i += 1; continue
        if a.startswith('--'):
            i += 1; continue
        if season is None and re.match(r'^\d{4}', a):
            season = a; i += 1; continue
        codes.append(a); i += 1

    if 'ALL' in codes:
        targets = list(LEAGUE_EXCEL_CONFIGS.keys())
    else:
        targets = codes

    for code in targets:
        cfg = LEAGUE_EXCEL_CONFIGS.get(code)
        if cfg:
            name, fn = cfg
        else:
            name = code
        excel_path = _resolve_excel(code, name, excel_arg, dir_arg)
        if not excel_path or not os.path.exists(excel_path):
            print(f"[SKIP] {code}: 找不到 Excel ({excel_path})")
            continue
        import_from_excel(code, cfg[1] if cfg else name, excel_path,
                          season=season, clear_existing=clear)
