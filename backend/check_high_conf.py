"""检查置信度90%的记录"""
import sqlite3
conn = sqlite3.connect('e:\\AI编程\\彩票系统V1.0（qoder）\\backend\\football_prediction_v2.db')
cursor = conn.cursor()

# 查找置信度高的记录
cursor.execute("""
    SELECT id, match_id, home_win_prob, draw_prob, away_win_prob, confidence, ev, ev_pass, predicted_direction
    FROM predictions
    WHERE confidence > 0.8
    ORDER BY confidence DESC
    LIMIT 10
""")
preds = cursor.fetchall()

print(f'Found {len(preds)} predictions with confidence > 80%')

print('\n=== Top records ===')
print('ID   MatchID  Home%   Draw%   Away%   Conf%    EV%     Pass   Dir')
for p in preds:
    conf_pct = p[5]*100 if p[5] else 0
    ev_pct = p[6]*100 if p[6] else 0
    print(f'{p[0]:<5} {p[1]:<7} {p[2]*100:.0f}%   {p[3]*100:.0f}%   {p[4]*100:.0f}%   {conf_pct:.0f}%   {ev_pct:.1f}%   {p[7]}   {p[8]}')

conn.close()
