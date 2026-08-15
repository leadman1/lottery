# -*- coding: utf-8 -*-
"""测试预测ID=222的比赛"""
import requests
import json
import sys
sys.stdout.reconfigure(encoding='utf-8')

r = requests.post('http://localhost:8000/api/predictions/predict/222', timeout=120)
print('Status:', r.status_code)

# 保存完整响应
with open('predict_result.json', 'w', encoding='utf-8') as f:
    json.dump(r.json(), f, indent=2, ensure_ascii=False)

print('结果已保存到 predict_result.json')

# 读取并显示
with open('predict_result.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

if data.get('code') == 0:
    pred = data.get('data', {})
    print('\n预测成功!')
    print('  推荐: %s' % pred.get('recommendation'))
    print('  置信度: %s' % pred.get('confidence'))
    print('  期望值: %s' % pred.get('expected_value'))
elif data.get('detail'):
    print('\n预测失败!')
    print('  detail: %s' % data.get('detail'))
else:
    print('\n预测失败!')
    print('  message: %s' % data.get('message'))
