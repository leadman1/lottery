"""
检查ID=4103的详细数据
"""
import sqlite3
conn = sqlite3.connect('e:\\AI编程\\彩票系统V1.0（qoder）\\backend\\football_prediction_v2.db')
cursor = conn.cursor()

cursor.execute("""
    SELECT p.id, p.home_win_prob, p.draw_prob, p.away_win_prob, 
           p.confidence, p.ev, p.ev_pass, p.predicted_direction,
           o.home_win, o.draw, o.away_win
    FROM predictions p
    JOIN odds o ON p.match_id = o.match_id
    WHERE p.id = 4103
""")
row = cursor.fetchone()

print('=== ID=4103 详细数据 ===')
print(f'概率: {row[1]*100:.0f}% / {row[2]*100:.0f}% / {row[3]*100:.0f}%')
print(f'赔率: {row[8]:.2f} / {row[9]:.2f} / {row[10]:.2f}')
print(f'置信度: {row[4]*100:.1f}%')
print(f'EV: {row[5]*100:.1f}%')
print(f'EV通过: {row[6]}')
print(f'预测方向: {row[7]}')

# 手动计算
home_prob, draw_prob, away_prob = row[1], row[2], row[3]
home_odds, draw_odds, away_odds = row[8], row[9], row[10]

home_ev = home_prob * home_odds - 1
draw_ev = draw_prob * draw_odds - 1
away_ev = away_prob * away_odds - 1

print(f'\n=== 手动EV计算 ===')
print(f'主胜EV: {home_prob:.2f} x {home_odds:.2f} - 1 = {home_ev:.2%}')
print(f'平局EV: {draw_prob:.2f} x {draw_odds:.2f} - 1 = {draw_ev:.2%}')
print(f'客胜EV: {away_prob:.2f} x {away_odds:.2f} - 1 = {away_ev:.2%}')

# 找最大EV
evs = {'home': home_ev, 'draw': draw_ev, 'away': away_ev}
best_dir = max(evs, key=evs.get)
best_ev = evs[best_dir]
best_prob = {'home': home_prob, 'draw': draw_prob, 'away': away_prob}[best_dir]

print(f'\n=== 最优方向 ===')
print(f'方向: {best_dir}')
print(f'概率: {best_prob:.2f}')
print(f'EV: {best_ev:.2%}')

# 置信度公式
conf = min(best_prob * (1 + best_ev), 1.0)
print(f'置信度 = min({best_prob:.2f} x (1 + {best_ev:.2f}), 1.0) = {conf:.2%}')

conn.close()
