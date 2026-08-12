-- ============================================
-- 足球彩票预测系统 - 数据库初始化脚本
-- PostgreSQL 15+
-- ============================================

-- 创建数据库
CREATE DATABASE football_prediction
    WITH ENCODING = 'UTF8'
    LC_COLLATE = 'zh_CN.UTF-8'
    LC_CTYPE = 'zh_CN.UTF-8';

\c football_prediction;

-- ============================================
-- 1. 球队表
-- ============================================
CREATE TABLE teams (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(100) NOT NULL UNIQUE,
    short_name      VARCHAR(20),
    logo_url        VARCHAR(500),
    league          VARCHAR(50) NOT NULL,
    country         VARCHAR(50),
    elo_rating      FLOAT DEFAULT 1500.0,
    attack_strength FLOAT,
    defense_strength FLOAT,
    home_advantage  FLOAT DEFAULT 1.1,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

COMMENT ON TABLE teams IS '球队信息表';
COMMENT ON COLUMN teams.elo_rating IS 'ELO评分，用于衡量球队实力';
COMMENT ON COLUMN teams.attack_strength IS '进攻强度指标';
COMMENT ON COLUMN teams.defense_strength IS '防守强度指标';
COMMENT ON COLUMN teams.home_advantage IS '主场优势系数';

-- ============================================
-- 2. 比赛表
-- ============================================
CREATE TABLE matches (
    id              SERIAL PRIMARY KEY,
    league          VARCHAR(50) NOT NULL,
    season          VARCHAR(20),
    round           VARCHAR(20),
    home_team_id    INTEGER NOT NULL REFERENCES teams(id),
    away_team_id    INTEGER NOT NULL REFERENCES teams(id),
    match_time      TIMESTAMPTZ NOT NULL,
    venue           VARCHAR(200),
    status          VARCHAR(20) DEFAULT 'scheduled',
    home_score      INTEGER,
    away_score      INTEGER,
    external_id     VARCHAR(50),
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

COMMENT ON TABLE matches IS '比赛信息表';
COMMENT ON COLUMN matches.status IS '比赛状态: scheduled/live/finished/postponed/cancelled';
COMMENT ON COLUMN matches.external_id IS '外部数据源比赛ID';

CREATE INDEX idx_matches_league ON matches(league);
CREATE INDEX idx_matches_match_time ON matches(match_time);
CREATE INDEX idx_matches_status ON matches(status);

-- ============================================
-- 3. 赔率表
-- ============================================
CREATE TABLE odds (
    id              SERIAL PRIMARY KEY,
    match_id        INTEGER NOT NULL REFERENCES matches(id) ON DELETE CASCADE,
    bookmaker       VARCHAR(100) NOT NULL,
    home_win        FLOAT NOT NULL,
    draw            FLOAT NOT NULL,
    away_win        FLOAT NOT NULL,
    over_2_5        FLOAT,
    under_2_5       FLOAT,
    handicap        FLOAT,
    handicap_home   FLOAT,
    handicap_away   FLOAT,
    fetched_at      TIMESTAMPTZ DEFAULT NOW()
);

COMMENT ON TABLE odds IS '赔率数据表';
COMMENT ON COLUMN odds.bookmaker IS '博彩公司名称';
COMMENT ON COLUMN odds.over_2_5 IS '大2.5球赔率';
COMMENT ON COLUMN odds.handicap IS '让球盘口';

CREATE INDEX idx_odds_match_id ON odds(match_id);
CREATE INDEX idx_odds_bookmaker ON odds(bookmaker);

-- ============================================
-- 4. 赔率变化历史表
-- ============================================
CREATE TABLE odds_history (
    id              SERIAL PRIMARY KEY,
    match_id        INTEGER NOT NULL REFERENCES matches(id) ON DELETE CASCADE,
    bookmaker       VARCHAR(100) NOT NULL,
    home_win        FLOAT NOT NULL,
    draw            FLOAT NOT NULL,
    away_win        FLOAT NOT NULL,
    recorded_at     TIMESTAMPTZ DEFAULT NOW()
);

COMMENT ON TABLE odds_history IS '赔率变化历史记录表，用于分析赔率走势';

CREATE INDEX idx_odds_history_match_id ON odds_history(match_id);

-- ============================================
-- 5. 预测记录表
-- ============================================
CREATE TABLE predictions (
    id                  SERIAL PRIMARY KEY,
    match_id            INTEGER NOT NULL REFERENCES matches(id),
    model_version       VARCHAR(50) NOT NULL,
    home_win_prob       FLOAT NOT NULL,
    draw_prob           FLOAT NOT NULL,
    away_win_prob       FLOAT NOT NULL,
    predicted_home_score FLOAT,
    predicted_away_score FLOAT,
    over_2_5_prob       FLOAT,
    confidence          FLOAT,
    recommendation      VARCHAR(50),
    is_correct          BOOLEAN,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

COMMENT ON TABLE predictions IS '预测记录表，存储每次预测的结果';
COMMENT ON COLUMN predictions.model_version IS '使用的模型版本号';
COMMENT ON COLUMN predictions.confidence IS '预测置信度 (0-1)';
COMMENT ON COLUMN predictions.is_correct IS '预测结果是否正确，赛后更新';

CREATE INDEX idx_predictions_match_id ON predictions(match_id);
CREATE INDEX idx_predictions_model_version ON predictions(model_version);

-- ============================================
-- 6. 预测准确率统计表
-- ============================================
CREATE TABLE prediction_accuracy (
    id                  SERIAL PRIMARY KEY,
    model_version       VARCHAR(50) NOT NULL,
    date                TIMESTAMPTZ NOT NULL,
    total_predictions   INTEGER DEFAULT 0,
    correct_predictions INTEGER DEFAULT 0,
    accuracy_rate       FLOAT DEFAULT 0.0,
    league              VARCHAR(50)
);

COMMENT ON TABLE prediction_accuracy IS '预测准确率统计表，按日期和联赛统计';

CREATE INDEX idx_prediction_accuracy_date ON prediction_accuracy(date);
CREATE INDEX idx_prediction_accuracy_model ON prediction_accuracy(model_version);

-- ============================================
-- 插入示例数据
-- ============================================
INSERT INTO teams (name, short_name, league, country, elo_rating, attack_strength, defense_strength) VALUES
('曼联', 'MUN', '英超', '英格兰', 1750.0, 1.35, 1.20),
('利物浦', 'LIV', '英超', '英格兰', 1850.0, 1.50, 1.10),
('皇马', 'RMA', '西甲', '西班牙', 1900.0, 1.55, 1.05),
('巴萨', 'BAR', '西甲', '西班牙', 1850.0, 1.48, 1.15),
('拜仁', 'BAY', '德甲', '德国', 1880.0, 1.52, 1.08),
('多特', 'BVB', '德甲', '德国', 1720.0, 1.38, 1.25),
('国米', 'INT', '意甲', '意大利', 1800.0, 1.42, 1.12),
('AC米兰', 'ACM', '意甲', '意大利', 1730.0, 1.30, 1.22);
