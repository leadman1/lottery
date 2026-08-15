# -*- coding: utf-8 -*-
"""
清理韩K联赛赛季数据
删除2020之前的赛季记录，与history_kleague保持一致
"""
import sqlite3
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = os.path.join(os.path.dirname(__file__), 'football_prediction_v2.db')

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print("=" * 70)
print("清理韩K联赛赛季数据")
print("=" * 70)

# 1. 查看 league_season 表中K1联赛的赛季
print("\n【1. league_season 表 K1联赛赛季】")
c.execute("SELECT season FROM league_season WHERE league_code='K1' ORDER BY season")
k1_seasons = [r[0] for r in c.fetchall()]
print(f"   赛季列表: {k1_seasons}")

# 2. 查看 history_kleague 表中的赛季
print("\n【2. history_kleague 表赛季】")
c.execute("SELECT DISTINCT season FROM history_kleague ORDER BY season")
hk_seasons = [r[0] for r in c.fetchall()]
print(f"   赛季列表: {hk_seasons}")

# 3. 删除2020之前的赛季记录
print("\n【3. 删除2020之前的赛季记录】")
# league_season 表
c.execute("DELETE FROM league_season WHERE league_code='K1' AND CAST(season AS INTEGER) < 2020")
deleted_league_season = c.rowcount
print(f"   league_season 删除: {deleted_league_season}条")

# 4. 检查其他可能需要清理的表
print("\n【4. 检查其他相关表】")

# team_season_stats 表
c.execute("SELECT COUNT(*) FROM team_season_stats WHERE league_code='K1' AND CAST(season AS INTEGER) < 2020")
old_stats = c.fetchone()[0]
print(f"   team_season_stats 2020之前记录: {old_stats}条")

# team_elo_round 表
c.execute("SELECT COUNT(*) FROM team_elo_round WHERE league_code='K1' AND CAST(season AS INTEGER) < 2020")
old_elo_round = c.fetchone()[0]
print(f"   team_elo_round 2020之前记录: {old_elo_round}条")

# 5. 删除旧数据
print("\n【5. 删除旧数据】")
# team_season_stats
c.execute("DELETE FROM team_season_stats WHERE league_code='K1' AND CAST(season AS INTEGER) < 2020")
deleted_stats = c.rowcount
print(f"   team_season_stats 删除: {deleted_stats}条")

# team_elo_round (K1联赛)
c.execute("DELETE FROM team_elo_round WHERE league_code='K1' AND CAST(season AS INTEGER) < 2020")
deleted_elo_round = c.rowcount
print(f"   team_elo_round K1删除: {deleted_elo_round}条")

# team_elo_round (KLEAGUE联赛也需要检查)
c.execute("DELETE FROM team_elo_round WHERE league_code='KLEAGUE' AND CAST(season AS INTEGER) < 2020")
deleted_elo_kleague = c.rowcount
print(f"   team_elo_round KLEAGUE删除: {deleted_elo_kleague}条")

conn.commit()

# 6. 验证结果
print("\n【6. 验证结果】")
c.execute("SELECT season FROM league_season WHERE league_code='K1' ORDER BY season")
remaining = [r[0] for r in c.fetchall()]
print(f"   league_season K1赛季: {remaining}")

c.execute("SELECT COUNT(*) FROM team_season_stats WHERE league_code='K1'")
print(f"   team_season_stats K1记录: {c.fetchone()[0]}条")

c.execute("SELECT COUNT(*) FROM team_elo_round WHERE league_code='K1'")
print(f"   team_elo_round K1记录: {c.fetchone()[0]}条")

c.execute("SELECT COUNT(*) FROM team_elo_round WHERE league_code='KLEAGUE'")
print(f"   team_elo_round KLEAGUE记录: {c.fetchone()[0]}条")

conn.close()
print("\n" + "=" * 70)
print("清理完成！")
print("=" * 70)

