"""
置信度校准分析
"""
import sqlite3
conn = sqlite3.connect('e:\\AI编程\\彩票系统V1.0（qoder）\\backend\\football_prediction_v2.db')
cursor = conn.cursor()

print('=== 置信度校准分析 ===')

# 获取有置信度和命中结果的预测
cursor.execute("""
    SELECT 
        p.confidence,
        p.is_correct,
        m.league
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    WHERE p.is_correct IS NOT NULL 
      AND p.confidence IS NOT NULL
      AND m.status = 'FINISHED'
""")
predictions = cursor.fetchall()

# 按置信度区间分组
bins = [(0, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 1.01)]
bin_names = ['0-30%', '30-50%', '50-70%', '70-90%', '90-100%']

calibration = {name: {'total': 0, 'correct': 0} for name in bin_names}

for conf, is_correct, league in predictions:
    for i, (low, high) in enumerate(bins):
        if low <= conf < high:
            calibration[bin_names[i]]['total'] += 1
            if is_correct:
                calibration[bin_names[i]]['correct'] += 1
            break

print('\n置信度校准表：')
print('置信度区间   | 预测数 | 命中数 | 预测命中率 | 校准建议')
print('-' * 60)
for name in bin_names:
    data = calibration[name]
    if data['total'] > 0:
        pred_rate = data['correct'] / data['total'] * 100
        # 计算校准偏移
        # 从区间取中间值作为预测置信度
        mid = (bins[bin_names.index(name)][0] + bins[bin_names.index(name)][1]) / 2
        offset = pred_rate - mid * 100
        suggestion = '[OK] 准确' if abs(offset) < 10 else ('[UP] 高估' if offset < 0 else '[DOWN] 低估')
        print(f'{name:11s} | {data["total"]:6d} | {data["correct"]:6d} | {pred_rate:8.1f}% | {suggestion}')
    else:
        print(f'{name:11s} |   0    |   0    |     -      | 无数据')

# 整体统计
total = sum(d['total'] for d in calibration.values())
correct = sum(d['correct'] for d in calibration.values())
print(f'\n总计: {total}条预测, {correct}个命中, 命中率{correct/total*100:.1f}%')

# Brier分数
cursor.execute("""
    SELECT p.confidence, p.is_correct
    FROM predictions p
    JOIN matches m ON p.match_id = m.id
    WHERE p.is_correct IS NOT NULL 
      AND p.confidence IS NOT NULL
      AND m.status = 'FINISHED'
""")
brier_scores = []
for conf, is_correct in cursor.fetchall():
    actual = 1 if is_correct else 0
    brier = (conf - actual) ** 2
    brier_scores.append(brier)

brier_avg = sum(brier_scores) / len(brier_scores) if brier_scores else 0
print(f'Brier分数: {brier_avg:.4f} (越小越好, 0=完美, 0.25=随机)')

conn.close()
