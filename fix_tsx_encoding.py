# -*- coding: utf-8 -*-
# 修复HistoryPatternView.tsx中的中文注释和盘口映射
import re

file_path = r'e:\AI编程\彩票系统V1.0（qoder）\frontend\src\pages\LeagueDataCenter\components\HistoryPatternView.tsx'

with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 替换注释和盘口映射
old_code = """  // 盘口文字转换
  const formatHandicap = (val: number | null | undefined) => {
    if (val == null) return '-';
    const map: {[key: number]: string} = {
      -2: '受让两球', -1.75: '受让球半/两球', -1.5: '受让球半', -1.25: '受让一球/球半',
      -1: '受让一球', -0.75: '受让半球/一球', -0.5: '受让半球', -0.25: '受让平手/半球',
      0: '平手', 0.25: '平手/半球', 0.5: '半球', 0.75: '半球/一球',
      1: '一球', 1.25: '一球/球半', 1.5: '球半', 1.75: '球半/两球', 2: '两球',
    };
    return map[val] || val.toString();
  };"""

new_code = """  // Handicap text conversion
  const formatHandicap = (val: number | null | undefined) => {
    if (val == null) return '-';
    const map: {[key: number]: string} = {
      [-2]: 'SR2', [-1.75]: 'SR1.75', [-1.5]: 'SR1.5', [-1.25]: 'SR1.25',
      [-1]: 'SR1', [-0.75]: 'SR0.75', [-0.5]: 'SR0.5', [-0.25]: 'SR0.25',
      [0]: '0', [0.25]: '0.25', [0.5]: '0.5', [0.75]: '0.75',
      [1]: '1', [1.25]: '1.25', [1.5]: '1.5', [1.75]: '1.75', [2]: '2',
    };
    return map[val] !== undefined ? map[val] : val.toString();
  };"""

if old_code in content:
    content = content.replace(old_code, new_code)
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print('Fixed!')
else:
    print('Pattern not found')
    # 显示相关部分
    idx = content.find('formatHandicap')
    if idx >= 0:
        print('Found at:', idx)
        print(content[idx:idx+500])
