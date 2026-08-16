# 彩票预测系统 - 架构工件清单

**项目**: 彩票预测系统 V1.0 (qoder)  
**生成日期**: 2026-08-15  
**使用的插件**: Architecture Visualization  
**使用的技能**: system-modeler, dependency-impact-analyzer, graphviz  

---

## 工件列表

| 文件 | 技能组合 | 描述 | 优先级 |
|------|----------|------|--------|
| `system-model.dot` | system-modeler + graphviz | 系统架构总图，展示前后端结构和外部依赖 | 高 |
| `capabilities.dot` | system-modeler + graphviz | 业务能力视图，展示8大核心能力和数据流 | 高 |
| `backtest-architecture.dot` | system-modeler + graphviz | 回测引擎插件化架构图 | 高 |
| `backend-dependencies.dot` | dependency-impact-analyzer + graphviz | 后端模块依赖关系图 | 中 |
| `architecture-understanding.md` | system-modeler | 架构理解文档，包含层级、模块、风险分析 | 高 |

---

## 使用说明

### 预览 DOT 文件

这些 `.dot` 文件可以使用以下方式预览：

1. **Qoder Canvas**: 将文件拖入 Canvas 面板
2. **Graphviz 在线**: 访问 https://dreampuf.github.io/GraphvizOnline/ 并粘贴 DOT 内容
3. **本地渲染**: 安装 Graphviz 后运行 `dot -Tpng file.dot -o file.png`

### 查看架构文档

打开 `architecture-understanding.md` 获取完整的架构分析，包括：
- 架构层级 (L0-L3)
- 核心模块分析
- 数据库架构
- 技术债务与风险
- 架构优势与弱点

---

## 架构概览

```
┌─────────────────────────────────────────────────────────────────┐
│                      彩票预测系统 V1.0                            │
├─────────────────────────────────────────────────────────────────┤
│  用户 ──→ [前端: React 20+页面] ──→ [后端: FastAPI 20路由] ──→ DB│
│                  ↑                           ↓                   │
│             [浏览器]              [采集服务: 竞彩+澳客+API-F]      │
├─────────────────────────────────────────────────────────────────┤
│  核心能力: 数据采集 | ELO计算 | 预测分析 | 回测验证 | 组单推荐     │
└─────────────────────────────────────────────────────────────────┘
```

---

## 关键发现

### 高优先级
1. **预测引擎** - 三源融合 + EV计算 是系统核心
2. **回测系统** - 插件化设计良好，支持策略扩展
3. **数据采集** - 依赖外部API，需要容错机制

### 中优先级
1. **ELO服务** - 多版本并存 (league_elo, team_elo_v2)
2. **组单服务** - 多种投注策略需要统一管理
3. **调度服务** - 定时任务需要监控和告警

### 建议改进
1. 统一API错误处理
2. 增加单元测试覆盖
3. 标准化日志格式
4. 集中化配置管理
5. 添加健康检查端点

---

**验证命令**:
```bash
# 查看架构目录
Get-ChildItem "e:\AI编程\彩票系统V1.0（qoder）\architecture"

# 渲染DOT为PNG (需要Graphviz)
dot -Tpng "e:\AI编程\彩票系统V1.0（qoder）\architecture\system-model.dot" -o "e:\AI编程\彩票系统V1.0（qoder）\architecture\system-model.png"
```
