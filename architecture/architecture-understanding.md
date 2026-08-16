# 彩票预测系统 V1.0 架构理解

## 概览

**项目**: 彩票预测系统 V1.0 (qoder)  
**技术栈**: FastAPI + React + TypeScript + SQLAlchemy  
**用途**: 足球比赛预测、投注策略推荐、数据分析

---

## 架构层级

### L0 - 业务能力

| 能力 | 描述 | 优先级 |
|------|------|--------|
| 数据采集 | 从竞彩网、澳客网、API-Football 获取数据 | 核心 |
| ELO计算 | 球队实力量化评分计算 | 核心 |
| 预测分析 | EV计算、置信度、三源融合预测 | 核心 |
| 回测验证 | 策略评估、命中率统计、ROI分析 | 重要 |
| 组单推荐 | 2串1、4串1、高赔双选、价值投注 | 核心 |
| 投注管理 | 投注单、记录追踪、盈亏统计 | 重要 |
| 数据展示 | 积分榜、赛程、分析报告 | 重要 |

### L1 - 系统上下文

```
用户 ──→ [前端: React] ──→ [后端: FastAPI] ──→ [数据库]
                ↑               ↓
                ↓          [采集服务]
                ↓               ↓
           [浏览器]      ┌─竞彩网─┬─澳客网─┬─API-Football─┘
```

### L2 - 容器视图

| 容器 | 技术 | 职责 |
|------|------|------|
| 前端 | React + TypeScript + Vite + Ant Design | 用户界面，20+页面 |
| 后端 | FastAPI + SQLAlchemy + APScheduler | API服务，业务逻辑 |
| 主数据库 | SQLite/PostgreSQL | 实时数据存储 |
| 历史数据库 | SQLite | 回测数据源 |

### L3 - 组件视图

#### 前端组件 (src/)
- **Pages**: Dashboard, Matches, Prediction, ParlayGenerator, DailyParlay, LeagueDataCenter, KLeagueAnalysis, Backtest, 等 20+ 页面
- **Components**: Layout, BetSlip, GitBackupPanel
- **API**: leagueData.ts
- **Contexts**: BetSlipContext

#### 后端组件 (app/)
- **Routers (20个)**: team, match, prediction, fetch, kleague, elo, bet_slip, history, league_config, analyzer, parlay, parlay_records, backtest, daily_parlay, value_double, value_double_v2, value_double_history, elo_system, team_elo_v2, league_data, git_backup, data_import, double_parlay
- **Services**: Prediction Engine, Elo Services, Scrapers, Scheduler, Backtest Engine, Auto Parlay
- **Models**: team, prediction, odds, league_elo, team_elo_v2, parlay_record, bet_slip, league_config
- **Schemas**: Pydantic 数据验证模型

---

## 核心模块分析

### 1. 预测引擎 (Prediction Engine)

**位置**: `backend/app/services/prediction_engine.py`

**功能**:
- 三源融合预测
- EV (期望值) 计算
- 置信度校准
- 冷门加权处理

**证据来源**: 
- `backend/app/routers/prediction.py` - 预测路由
- `backend/app/services/` - 预测相关服务

### 2. ELO 评分系统

**位置**: `backend/app/services/elo_*.py`

**功能**:
- 球队实力量化
- 历史ELO追溯
- 分赛季计算
- 主场优势调整

**证据来源**:
- `backend/app/models/league_elo.py`
- `backend/app/models/team_elo_v2.py`
- `backend/app/routers/elo.py`
- `backend/app/routers/team_elo_v2.py`

### 3. 回测系统 (插件化)

**位置**: `backend/app/services/backtest/`

**架构**:
```
Backtest Engine
├── Plugins/
│   ├── Predictors/ (v3_fusion, real_engine)
│   ├── Filters/ (confidence, odds_range, value_bet, cold_surprise)
│   ├── Evaluators/ (hit_rate, roi)
│   ├── Strategies/ (win_draw_win, value_bet, cold_surprise)
│   └── Data Sources/ (history_db)
└── Core/ (strategy, config)
```

**证据来源**:
- `backend/app/services/backtest/plugins/` - 插件目录
- `backend/daily_parlay_config.json` - 策略配置

### 4. 数据采集

**位置**: `backend/app/services/jingcai_scraper.py`, `okooo_scraper.py`

**数据源**:
- 竞彩网 API (uniform版本)
- 澳客网 API
- API-Football (赔率数据)

**证据来源**:
- `backend/app/services/jingcai_scraper.py`
- `backend/app/services/okooo_scraper.py`
- `backend/app/routers/fetch.py`

### 5. 自动组单

**位置**: `backend/app/services/auto_parlay.py`, `daily_parlay.py`

**功能**:
- 每日2串1推荐
- 4串1高赔策略
- 价值投注发现
- 回本追盈计算

**证据来源**:
- `backend/app/routers/daily_parlay.py`
- `backend/app/routers/value_double.py`
- `backend/app/routers/value_double_v2.py`

---

## 数据库架构

### 主数据库表

| 表名 | 用途 | 关键字段 |
|------|------|----------|
| teams | 球队信息 | id, name, league_id |
| league_data | 联赛数据 | id, league_id, season, round |
| league_elo | ELO评分 | team_id, elo_rating, round |
| team_elo_v2 | ELO v2 | 增强版ELO计算 |
| odds | 赔率数据 | match_id, home_odds, draw_odds, away_odds |
| prediction | 预测结果 | match_id, ev, confidence, prediction |
| prediction_rules | 预测规则 | 规则配置存储 |
| parlay_record | 投注记录 | 投注单追踪 |
| bet_slip | 投注单 | 用户投注单 |

### 历史数据库表

| 表名 | 用途 |
|------|------|
| 历史各联赛表 | 德甲, 德乙, 韩K, J1, J2, 荷甲, 法甲等 |
| 历史赔率表 | historical_odds_* |

---

## 技术债务与风险

### 已识别的风险

1. **依赖外部API稳定性**
   - 竞彩网API路径变更历史
   - 澳客网API可用性不确定

2. **ELO计算复杂度**
   - 分赛季初始化
   - 多联赛配置差异
   - 主场优势参数调整

3. **回测系统扩展性**
   - 插件接口标准化
   - 配置管理一致性

4. **数据一致性**
   - 多数据源融合
   - 历史数据迁移
   - 联赛配置同步

---

## 架构优势

1. **前后端分离**: REST API 解耦
2. **插件化设计**: 回测系统支持扩展
3. **多数据源**: 竞彩+澳客+API-Football 三源融合
4. **定时任务**: APScheduler 自动采集和更新
5. **丰富的页面**: 20+ 业务页面覆盖完整流程

---

## 架构弱点

1. **缺少API文档**: OpenAPI/Swagger 文档不完整
2. **测试覆盖**: 缺少单元测试和集成测试
3. **日志规范**: 日志级别和格式不统一
4. **配置分散**: 多个配置文件位置不集中
5. **错误处理**: 部分API缺少统一的错误处理

---

## 生成的架构工件

| 文件 | 类型 | 描述 |
|------|------|------|
| `system-model.dot` | Graphviz DOT | 系统架构总图 |
| `capabilities.dot` | Graphviz DOT | 业务能力视图 |
| `backtest-architecture.dot` | Graphviz DOT | 回测引擎架构 |
| `architecture-understanding.md` | Markdown | 架构理解文档 |

---

**生成时间**: 2026-08-15  
**使用的技能**: system-modeler + graphviz  
**证据来源**: 代码结构分析, main.py, 目录树, 配置文件
