# 回测参数调优 Skill

## 功能

标准化执行回测网格搜索参数调优流程，比较不同参数组合下的命中率、ROI等核心指标。

## 使用场景

当用户需要：
- 测试不同置信度阈值对命中率的影响
- 优化价值投注偏差阈值
- 比较不同策略参数的效果
- 寻找最优冷门过滤条件

## 使用方法

```
/backtest-tuning --league K1 --strategy value_bet --param confidence_threshold [0.5,0.55,0.6,0.65,0.7]
```

## 参数说明

| 参数 | 必填 | 说明 | 示例 |
|------|------|------|------|
| --league | 是 | 联赛代码 | K1, K2, SWE, NOR, UCL |
| --strategy | 是 | 策略名称 | value_bet, cold_surprise, win_draw_win |
| --param | 是 | 参数名:值列表 | confidence_threshold [0.5,0.6,0.7] |
| --start-date | 否 | 开始日期 | 2026-01-01 |
| --end-date | 否 | 结束日期 | 2026-08-01 |
| --output | 否 | 输出格式 | csv, json (默认csv) |

## 执行流程

1. 读取现有回测引擎 `backend/app/services/backtest/core/engine.py`
2. 使用 `run_grid_search()` 方法执行参数网格搜索
3. 收集每组参数的：命中率、ROI、交易数量
4. 输出对比表格和最优参数建议

## 输出示例

```
参数调优结果对比
=================================================================
参数组合                    | 命中率  | ROI    | 交易数 | 推荐
-----------------------------------------------------------------
confidence=0.50             | 52.3%   | +3.2%  | 245    |
confidence=0.55             | 54.1%   | +4.8%  | 198    | ★
confidence=0.60             | 56.7%   | +5.1%  | 156    | ★
confidence=0.65             | 58.2%   | +4.3%  | 112    |
confidence=0.70             | 59.8%   | +2.1%  | 78     |
=================================================================
最优参数: confidence_threshold=0.60 (命中率56.7%, ROI+5.1%)
```

## 实现文件

- 核心引擎: `backend/app/services/backtest/core/engine.py` (line 375 `run_grid_search`)
- 配置管理: `backend/app/services/backtest/core/config.py`
- 评估器: `backend/app/services/backtest/plugins/evaluators/`

## 验证标准

执行后应输出：
1. 所有参数组合的对比表
2. 最优参数推荐
3. 结果保存到 `results/backtest_tuning_YYYYMMDD_HHMMSS.csv`
