"""详细检查预测记录的EV值"""
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
cursor = conn.cursor()

# 获取最近生成的几条记录的详细数据
cursor.execute('''
SELECT
    p.id,
    p.predicted_direction,
    p.home_win_prob,
    p.draw_prob,
    p.away_win_prob,
    p.confidence,
    p.ev,
    p.ev_pass,
    o.home_win,
    o.draw,
    o.away_win
FROM predictions p
LEFT JOIN odds o ON p.match_id = o.match_id
WHERE p.id >= 4100
ORDER BY p.id DESC
LIMIT 30
''')

print('最近30条预测记录详细:')
print(f'{"ID":<6} {"方向":<10} {"主胜%":<8} {"平%":<8} {"客胜%":<8} {"置信度":<10} {"EV":<10} {"通过":<6} {"主赔":<8} {"平赔":<8} {"客赔":<8}')
print('-' * 100)

for row in cursor.fetchall():
    id_, direction, home_p, draw_p, away_p, conf, ev, ev_pass, h_odds, d_odds, a_odds = row
    # 计算EV
    if direction == 'home_win' and h_odds:
        calc_ev = home_p * h_odds - 1
    elif direction == 'draw' and d_odds:
        calc_ev = draw_p * d_odds - 1
    elif direction == 'away_win' and a_odds:
        calc_ev = away_p * a_odds - 1
    else:
        calc_ev = None
    
    print(f'{id_:<6} {str(direction or "无"):<10} {home_p or 0:<8.1%} {draw_p or 0:<8.1%} {away_p or 0:<8.1%} {conf or 0:<10.2%} {ev or 0:<10.2%} {str(ev_pass):<6} {h_odds or 0:<8.2f} {d_odds or 0:<8.2f} {a_odds or 0:<8.2f}')

conn.close()
