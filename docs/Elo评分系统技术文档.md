# Elo评分系统技术文档

## 一、基础公式

### 1.1 期望得分计算

```
E(A胜) = 1 / (1 + 10^((B - A + H) / 400))
```

其中：
- `E(A胜)`: A队获胜的期望概率
- `A`: A队当前Elo
- `B`: B队当前Elo  
- `H`: 主场优势值

### 1.2 Elo变化计算

```
ΔElo = K × (S - E)
```

其中：
- `ΔElo`: Elo变化量
- `K`: K因子（学习率）
- `S`: 实际得分（胜=1, 平=0.5, 负=0）
- `E`: 期望得分

### 1.3 更新Elo

```
NewElo = OldElo + ΔElo
NewElo = clamp(NewElo, MIN_ELO, MAX_ELO)
```

---

## 二、参数配置

| 参数 | 默认值 | 说明 |
|------|--------|------|
| INITIAL_ELO | 1500 | 新球队初始Elo |
| K_FACTOR | 32 | 学习率，越大约敏感 |
| HOME_ADVANTAGE | 50 | 主场优势加成 |
| MIN_ELO | 1000 | Elo下限 |
| MAX_ELO | 2000 | Elo上限 |
| REGRESSION_FACTOR | 0.90 | 赛季回归系数 |

---

## 三、赛季过渡机制

### 3.1 问题背景

传统Elo系统的问题是：**赛季间Elo完全继承，导致弱队可能长期保持低Elo，强队长期保持高Elo，无法体现休赛期的实力变化**。

### 3.2 回归公式

```
新赛季初始Elo = 联赛平均Elo × (1 - 回归系数) + 上赛季Elo × 回归系数
```

简化写法：
```
新Elo = 联赛平均 × (1 - factor) + 旧Elo × factor
```

其中 `factor = 0.90`，表示向联赛平均回归10%。

### 3.3 回归效果示例

假设联赛平均Elo = 1700：

| 球队 | 上赛季Elo | 计算过程 | 新赛季Elo | 变化 |
|------|-----------|----------|-----------|------|
| 强队A | 1850 | 1700×0.1 + 1850×0.9 | 1835 | -15 |
| 弱队B | 1550 | 1700×0.1 + 1550×0.9 | 1565 | +15 |
| 中游C | 1700 | 1700×0.1 + 1700×0.9 | 1700 | 0 |

**效果**：
- 弱队不会永远弱，会向联赛平均靠拢
- 强队也会适度回调
- 中游球队基本不变

### 3.4 升降级处理

#### 继续参赛球队
- 应用回归公式

#### 新升级球队
```
新Elo = 1500 × (1 - 0.8) + 联赛平均 × 0.8
```
即80%使用联赛平均Elo，模拟升级球队实力。

#### 降级球队
- 保留原Elo但应用衰减系数(0.95)

---

## 四、计算流程

### 4.1 单场比赛Elo计算

```
1. 获取主队当前Elo (home_elo)
2. 获取客队当前Elo (away_elo)
3. 计算期望得分：
   - 主场期望 = 1 / (1 + 10^((away_elo + 50 - home_elo) / 400))
   - 客场期望 = 1 - 主场期望
4. 根据比赛结果确定实际得分：
   - 主队胜: (1, 0)
   - 平局: (0.5, 0.5)
   - 主队负: (0, 1)
5. 计算变化量：
   - Δhome = 32 × (S_home - E_home)
   - Δaway = 32 × (S_away - E_away)
6. 更新Elo：
   - home_elo_new = clamp(home_elo + Δhome, 1000, 2000)
   - away_elo_new = clamp(away_elo + Δaway, 1000, 2000)
```

### 4.2 赛季过渡计算

```
1. 获取上赛季末所有球队的Elo
2. 计算联赛平均Elo
3. 对每支球队应用回归公式
4. 记录过渡日志（可选）
5. 保存新赛季初始Elo
```

### 4.3 完整导入流程

```
for each_season in sorted(seasons):
    if is_not_first_season:
        # 1. 处理赛季过渡
        apply_season_transition(prev_season, current_season)
    
    # 2. 按轮次处理比赛
    for each_round in season.rounds:
        for each_match in round.matches:
            # 计算并更新Elo
            calculate_and_update_elo(home_team, away_team, score)
        
        # 3. 保存轮次Elo快照
        save_round_snapshot(all_teams_elo)
        
        # 4. 计算并保存积分榜
        calculate_and_save_standings()
    
    prev_season = current_season
```

---

## 五、数据模型

### 5.1 TeamEloCurrent - 当前Elo

| 字段 | 类型 | 说明 |
|------|------|------|
| team_name | VARCHAR | 球队名称 |
| league_code | VARCHAR | 联赛代码 |
| elo_rating | FLOAT | 当前Elo |
| elo_initial | FLOAT | 初始Elo |
| match_count | INT | 累计比赛数 |
| win_count | INT | 胜场数 |
| draw_count | INT | 平场数 |
| loss_count | INT | 负场数 |

### 5.2 TeamEloRound - Elo快照

| 字段 | 类型 | 说明 |
|------|------|------|
| league_code | VARCHAR | 联赛代码 |
| season | VARCHAR | 赛季 |
| round_number | INT | 轮次 |
| team_name | VARCHAR | 球队名称 |
| elo | FLOAT | 该轮结束后Elo |

### 5.3 TeamEloSeasonTransition - 赛季过渡

| 字段 | 类型 | 说明 |
|------|------|------|
| league_code | VARCHAR | 联赛代码 |
| from_season | VARCHAR | 起始赛季 |
| to_season | VARCHAR | 目标赛季 |
| team_name | VARCHAR | 球队名称 |
| old_elo | FLOAT | 过渡前Elo |
| new_elo | FLOAT | 过渡后Elo |
| adjustment_reason | VARCHAR | 调整原因 |

---

## 六、API接口

### 6.1 Elo排行榜

```
GET /api/v2/elo/standings/{league_code}

返回：
{
    "data": {
        "standings": [
            {"team_name": "全北现代", "elo_rating": 1821.3},
            ...
        ]
    }
}
```

### 6.2 球队Elo详情

```
GET /api/v2/elo/teams/{league_code}/{team_name}

返回：
{
    "data": {
        "team_name": "全北现代",
        "elo_rating": 1821.3,
        "match_count": 150,
        "win_rate": 0.65
    }
}
```

### 6.3 Elo历史走势

```
GET /api/v2/elo/history/{league_code}?limit=20

返回：
{
    "data": {
        "history": [
            {"round": 31, "avg_elo": 2073.1, "max_elo": 2549.7, "min_elo": 1466.5},
            ...
        ]
    }
}
```

### 6.4 赛季过渡记录

```
GET /api/v2/elo/transitions/{league_code}

返回：
{
    "data": {
        "transitions": [
            {
                "team_name": "全北现代",
                "from_season": "2024",
                "to_season": "2025",
                "old_elo": 1800.0,
                "new_elo": 1810.0,
                "adjustment_reason": "continued"
            },
            ...
        ]
    }
}
```

### 6.5 球队Elo对比

```
GET /api/v2/elo/compare/{league_code}?teams=全北现代,上海海港

返回：
{
    "data": {
        "teams": [
            {"team_name": "全北现代", "elo": 1821.3, "elo_level": "强队"},
            {"team_name": "上海海港", "elo": 1750.0, "elo_level": "中上"}
        ]
    }
}
```

---

## 七、Elo等级划分

| Elo范围 | 等级描述 | 颜色标识 |
|---------|----------|----------|
| 1700+ | 顶级强队 | 🔴 红色 |
| 1600-1700 | 强队 | 🟠 橙色 |
| 1500-1600 | 中上 | 🟢 绿色 |
| 1400-1500 | 中游 | 🔵 蓝色 |
| 1300-1400 | 中下 | 🟣 紫色 |
| <1300 | 弱旅 | ⚪ 灰色 |

---

## 八、配置示例

```python
# 基础配置
INITIAL_ELO = 1500
K_FACTOR = 32
HOME_ADVANTAGE = 50
MIN_ELO = 1000
MAX_ELO = 2000

# 赛季回归配置
REGRESSION_FACTOR = 0.90  # 回归系数，可调整

# 排名调整（可选）
CHAMPION_BONUS = 50      # 冠军加成
TOP3_BONUS = 30          # 前3加成
RELEGATION_PENALTY = -30 # 降级区惩罚
```

---

## 九、回归系数调优建议

| 场景 | 推荐系数 | 说明 |
|------|----------|------|
| 联赛稳定 | 0.85-0.90 | 实力变化不大 |
| 联赛变化大 | 0.75-0.85 | 较多升降级 |
| 青少年联赛 | 0.70-0.80 | 球员成长快 |
| 杯赛/淘汰赛 | 0.90-0.95 | 样本少，需稳定 |

---

## 十、代码实现位置

| 文件 | 说明 |
|------|------|
| `app/services/enhanced_elo.py` | Elo计算核心逻辑 |
| `app/services/season_transition.py` | 赛季过渡服务 |
| `app/routers/team_elo_v2.py` | API接口 |
| `app/models/team_elo_v2.py` | 数据模型 |
| `import_league.py` | 数据导入脚本 |

---

## 十一、与国际标准Elo的对比

| 特性 | 国际标准 | 我们的系统 |
|------|----------|------------|
| 基础公式 | ✅ 相同 | ✅ 相同 |
| K因子 | 固定20-40 | 固定32 |
| 主场优势 | ❌ 无 | ✅ 有(+50) |
| 联赛隔离 | ❌ 无 | ✅ 有 |
| 赛季回归 | ❌ 无 | ✅ 有 |
| 升降级处理 | ❌ 无 | ✅ 有 |
| Elo等级描述 | ❌ 无 | ✅ 有 |

---

*文档版本: v2.0*
*最后更新: 2026-08-10*
