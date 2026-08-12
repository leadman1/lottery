# 数据库配置指南

本文档说明足球彩票预测系统的数据库配置选项。

## 快速开始（SQLite - 推荐）

SQLite 是默认配置，开箱即用，无需额外安装。

### 1. 复制配置文件
```bash
cd backend
cp .env.example .env
```

### 2. 启动应用
应用启动时会自动创建数据库表结构。

或手动初始化：
```bash
python init_db.py
```

### 3. 验证状态
```bash
python init_db.py --check
```

---

## 从 SQLite 迁移到 PostgreSQL（生产环境）

### 前置条件

1. 安装 PostgreSQL 15+
2. 安装 psycopg2-binary: `pip install psycopg2-binary`

### 步骤

#### 1. 创建 PostgreSQL 数据库

```bash
# 连接 PostgreSQL
psql -U postgres

# 创建数据库
CREATE DATABASE football_prediction;

# 退出
\q
```

#### 2. 修改配置文件

编辑 `backend/.env` 文件：

```env
# 注释掉 SQLite
# DATABASE_URL=sqlite:///./football_prediction_v2.db

# 取消注释 PostgreSQL
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/football_prediction
```

#### 3. 初始化 PostgreSQL 数据库

```bash
cd backend
python init_db.py --type postgresql
```

#### 4. 迁移现有数据（可选）

如果需要迁移 SQLite 中的历史数据：

```bash
# 导出 SQLite 数据
sqlite3 football_prediction_v2.db ".dump" > sqlite_export.sql

# 转换并导入 PostgreSQL
# 需要手动调整语法（SERIAL -> BIGSERIAL, TEXT -> TIMESTAMPTZ 等）
psql -U postgres -d football_prediction -f sqlite_export.sql
```

---

## 数据库类型对比

| 特性 | SQLite | PostgreSQL |
|------|--------|------------|
| 安装难度 | 无需安装 | 需要安装配置 |
| 并发支持 | 低（单写） | 高 |
| 数据量 | < 100万条 | 无限制 |
| 适用场景 | 开发/测试 | 生产环境 |
| 备份方式 | 复制文件 | pg_dump |
| 启动速度 | 快 | 中等 |

---

## 常用命令

### 检查数据库状态
```bash
python init_db.py --check
```

### 重置数据库（危险！）
```bash
python init_db.py --reset
```

### 导出数据库结构
```bash
python init_db.py --export-schema
```

---

## 故障排除

### SQLite 锁定问题
如果遇到 "database is locked" 错误：
1. 确保没有其他进程正在写入数据库
2. 检查 `database.py` 中的 `check_same_thread=False` 配置

### PostgreSQL 连接失败
1. 确认 PostgreSQL 服务正在运行
2. 检查 `pg_hba.conf` 中的认证配置
3. 验证用户名密码正确

### 表结构不同步
如果模型定义更改后表结构未更新：
```bash
# 方法1：重置数据库
python init_db.py --reset
python init_db.py

# 方法2：手动删除特定表后重启应用
```

---

## 文件说明

| 文件 | 说明 |
|------|------|
| `database/init_sqlite.sql` | SQLite 初始化 SQL 脚本 |
| `init_db.py` | 数据库初始化工具 |
| `app/models/` | SQLAlchemy 模型定义 |
| `app/database.py` | 数据库连接配置 |
| `app/config.py` | 应用配置（包含 DATABASE_URL） |
