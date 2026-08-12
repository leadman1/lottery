from app.services.history_predictor import HistoryPredictor
import time

# 测试K联赛
start = time.time()
predictor = HistoryPredictor('../database/K联赛/history.db')
print(f'初始化耗时: {time.time()-start:.2f}s')
print(f'比赛数: {len(predictor.matches)}')

# 预测一场比赛
start = time.time()
result = predictor.predict_match('全北现代', '水原三星', '2024-01-01', 1.8, 3.5, 4.0)
print(f'单次预测耗时: {time.time()-start:.4f}s')
if result:
    print(f'预测结果: 主胜{result["home_prob"]:.1%}, 平局{result["draw_prob"]:.1%}, 客胜{result["away_prob"]:.1%}')
    print(f'数据来源: {result["source"]}')
else:
    print('预测失败')

predictor.close()
