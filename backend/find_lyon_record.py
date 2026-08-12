"""
查找用户看到的里昂比赛记录
"""
import sqlite3
conn = sqlite3.connect('e:\\AI编程\\彩票系统V1.0（qoder）\\backend\\football_prediction_v2.db')
cursor = conn.cursor()

# 查找08-12日期的里昂比赛
cursor.execute("""
    SELECT p.id, p.home_win_prob, p.draw_prob, p.away_win_prob, 
           p.confidence, p.ev, p.predicted_direction,
           o.home_win, o.draw, o.away_win
    FROM predictions p
    JOIN odds o ON p.match_id = o.match_id
    JOIN matches m ON p.match_id = m.id
    JOIN teams ht ON m.home_team_id = ht.id
    JOIN teams at ON m.away_team_id = at.id
    WHERE (ht.name LIKE '%里昂%' OR at.name LIKE '%里昂%')
      AND p.home_win_prob BETWEEN 0.30 AND 0.32
      AND p.draw_prob BETWEEN 0.26 AND 0.28
      AND p.away_win_prob BETWEEN 0.40 AND 0.42
""")

print('=== 匹配里昂比赛的记录 ===')
for row in cursor.fetchall():
    print(f'\nID: {row[0]}')
    print(f'概率: {row[1]*100:.0f}% / {row[2]*100:.0f}% / {row[3]*100:.0f}%')
    print(f'赔率: {row[7]:.2f} / {row[8]:.2f} / {row[9]:.2f}')
    print(f'置信度: {row[4]*100:.1f}%')
    print(f'EV: {row[5]*100:.1f}%')
    print(f'方向: {row[6]}')
    
    # 计算各方向EV
    home_ev = row[1] * row[7] - 1
    draw_ev = row[2] * row[8] - 1
    away_ev = row[3] * row[9] - 1
    
    print(f'EV计算: 主={home_ev:.1%}, 平={draw_ev:.1%}, 客={away_ev:.1%}')

conn.close()
