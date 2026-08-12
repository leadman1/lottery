"""检查里昂比赛详细数据"""
import sqlite3
conn = sqlite3.connect('e:\\AI编程\\彩票系统V1.0（qoder）\\backend\\football_prediction_v2.db')
cursor = conn.cursor()

# 查找里昂相关比赛 - 使用team表关联
cursor.execute("""
    SELECT p.id, p.match_id, p.home_win_prob, p.draw_prob, p.away_win_prob, 
           p.confidence, p.ev, p.predicted_direction,
           o.home_win, o.draw, o.away_win,
           m.match_date, m.home_team_id, m.away_team_id
    FROM predictions p
    JOIN odds o ON p.match_id = o.match_id
    JOIN matches m ON p.match_id = m.id
    JOIN teams ht ON m.home_team_id = ht.id
    JOIN teams at ON m.away_team_id = at.id
    WHERE ht.name LIKE '%里昂%' OR at.name LIKE '%里昂%'
""")

print('=== 里昂比赛详细数据 ===')
print('ID   概率(主/平/客)        赔率(主/平/客)           置信度    EV        方向')
for row in cursor.fetchall():
    print(f"{row[0]:4d}  {row[2]*100:.0f}/{row[3]*100:.0f}/{row[4]*100:.0f}%  "
          f"{row[8]:.2f}/{row[9]:.2f}/{row[10]:.2f}  {row[5]*100:.1f}%  {row[6]*100:.1f}%  {row[7]}")

# 计算各方向EV
cursor.execute("""
    SELECT p.home_win_prob, p.draw_prob, p.away_win_prob, 
           o.home_win, o.draw, o.away_win
    FROM predictions p
    JOIN odds o ON p.match_id = o.match_id
    JOIN matches m ON p.match_id = m.id
    JOIN teams ht ON m.home_team_id = ht.id
    JOIN teams at ON m.away_team_id = at.id
    WHERE ht.name LIKE '%里昂%' OR at.name LIKE '%里昂%'
    LIMIT 1
""")
row = cursor.fetchone()
if row:
    home_prob, draw_prob, away_prob = row[0], row[1], row[2]
    home_odds, draw_odds, away_odds = row[3], row[4], row[5]
    
    home_ev = home_prob * home_odds - 1
    draw_ev = draw_prob * draw_odds - 1
    away_ev = away_prob * away_odds - 1
    
    print(f'\n=== EV计算 ===')
    print(f'主胜EV: {home_prob:.2f} x {home_odds:.2f} - 1 = {home_ev:.2%}')
    print(f'平局EV: {draw_prob:.2f} x {draw_odds:.2f} - 1 = {draw_ev:.2%}')
    print(f'客胜EV: {away_prob:.2f} x {away_odds:.2f} - 1 = {away_ev:.2%}')
    
    # 置信度计算
    best_ev = max(home_ev, draw_ev, away_ev)
    best_dir = ['home', 'draw', 'away'][[home_ev, draw_ev, away_ev].index(best_ev)]
    best_prob = [home_prob, draw_prob, away_prob][[home_ev, draw_ev, away_ev].index(best_ev)]
    
    print(f'\n=== 置信度计算 ===')
    print(f'最优方向: {best_dir}')
    print(f'最优概率: {best_prob:.2f}')
    print(f'最优EV: {best_ev:.2%}')
    print(f'置信度 = min({best_prob:.2f} x (1 + {best_ev:.2f}), 1.0) = {min(best_prob * (1 + best_ev), 1.0):.2%}')

conn.close()
