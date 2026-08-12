-- ============================================
-- 足球彩票预测系统 - SQLite 数据库初始化脚本
-- 适用于开发环境，开箱即用
-- ============================================

-- 注意：SQLite 使用 AUTOINCREMENT 而非 SERIAL
-- 注意：SQLite 不支持 TIMESTAMPTZ，使用 TEXT 存储 ISO 格式时间

-- ============================================
-- 1. 球队表
-- ============================================
CREATE TABLE IF NOT EXISTS teams (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            VARCHAR(100) NOT NULL UNIQUE,
    short_name      VARCHAR(20),
    logo_url        VARCHAR(500),
    league          VARCHAR(50) NOT NULL,
    country         VARCHAR(50),
    elo_rating      FLOAT DEFAULT 1500.0,
    elo_rating_league FLOAT DEFAULT 1500.0,
    elo_rating_cup  FLOAT DEFAULT 1500.0,
    elo_season      VARCHAR(20),
    elo_updated_at  TEXT,
    elo_source      VARCHAR(50),
    attack_strength FLOAT,
    defense_strength FLOAT,
    home_advantage  FLOAT DEFAULT 1.1,
    created_at      TEXT DEFAULT (datetime('now')),
    updated_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_teams_league ON teams(league);
CREATE INDEX IF NOT EXISTS idx_teams_name ON teams(name);

-- ============================================
-- 2. 球队ELO历史记录表
-- ============================================
CREATE TABLE IF NOT EXISTS team_elo_history (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    team_id         INTEGER NOT NULL REFERENCES teams(id) ON DELETE CASCADE,
    season          VARCHAR(20) NOT NULL,
    competition_type VARCHAR(20) DEFAULT 'all',
    elo_rating      FLOAT NOT NULL,
    rank            INTEGER,
    source          VARCHAR(50) DEFAULT 'manual',
    source_url      VARCHAR(500),
    collected_at    TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_team_elo_history_team ON team_elo_history(team_id);
CREATE INDEX IF NOT EXISTS idx_team_elo_history_season ON team_elo_history(season);

-- ============================================
-- 3. 比赛表
-- ============================================
CREATE TABLE IF NOT EXISTS matches (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    league          VARCHAR(50) NOT NULL,
    season          VARCHAR(20),
    round           VARCHAR(20),
    home_team_id    INTEGER NOT NULL REFERENCES teams(id),
    away_team_id    INTEGER NOT NULL REFERENCES teams(id),
    match_time      TEXT NOT NULL,
    venue           VARCHAR(200),
    status          TEXT DEFAULT 'scheduled',
    home_score      INTEGER,
    away_score      INTEGER,
    half_score      VARCHAR(20),
    total_goals     INTEGER,
    half_full_result VARCHAR(10),
    external_id     VARCHAR(50),
    match_num       VARCHAR(20),
    match_date      TEXT,
    created_at      TEXT DEFAULT (datetime('now')),
    updated_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_matches_league ON matches(league);
CREATE INDEX IF NOT EXISTS idx_matches_match_time ON matches(match_time);
CREATE INDEX IF NOT EXISTS idx_matches_status ON matches(status);
CREATE INDEX IF NOT EXISTS idx_matches_home_team ON matches(home_team_id);
CREATE INDEX IF NOT EXISTS idx_matches_away_team ON matches(away_team_id);

-- ============================================
-- 4. 赔率表
-- ============================================
CREATE TABLE IF NOT EXISTS odds (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id        INTEGER NOT NULL REFERENCES matches(id) ON DELETE CASCADE,
    bookmaker       VARCHAR(100) NOT NULL,

    -- 胜平负 (HAD)
    home_win        FLOAT NOT NULL,
    draw            FLOAT NOT NULL,
    away_win        FLOAT NOT NULL,

    -- 让球胜平负 (HHAD)
    handicap        FLOAT,
    handicap_home   FLOAT,
    handicap_draw   FLOAT,
    handicap_away   FLOAT,

    -- 比分赔率 (CRS) - JSON
    score_odds      TEXT,

    -- 总进球赔率 (TTG) - JSON
    total_goals_odds TEXT,

    -- 半全场赔率 (HAFU) - JSON
    half_full_odds  TEXT,

    fetched_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_odds_match_id ON odds(match_id);
CREATE INDEX IF NOT EXISTS idx_odds_bookmaker ON odds(bookmaker);

-- ============================================
-- 5. 赔率变化历史表
-- ============================================
CREATE TABLE IF NOT EXISTS odds_history (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id        INTEGER NOT NULL REFERENCES matches(id) ON DELETE CASCADE,
    bookmaker       VARCHAR(100) NOT NULL,
    home_win        FLOAT NOT NULL,
    draw            FLOAT NOT NULL,
    away_win        FLOAT NOT NULL,
    handicap        FLOAT,
    recorded_at     TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_odds_history_match ON odds_history(match_id);

-- ============================================
-- 6. 比赛特征分析表
-- ============================================
CREATE TABLE IF NOT EXISTS match_features (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id        INTEGER NOT NULL UNIQUE REFERENCES matches(id) ON DELETE CASCADE,
    home_stats      TEXT,
    away_stats      TEXT,
    goal_avg        TEXT,
    loss_goal_avg   TEXT,
    same_home_away  TEXT,
    last_match      TEXT,
    fetched_at      TEXT DEFAULT (datetime('now')),
    updated_at      TEXT DEFAULT (datetime('now'))
);

-- ============================================
-- 7. 历史交锋记录表
-- ============================================
CREATE TABLE IF NOT EXISTS head_to_head (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id        INTEGER NOT NULL REFERENCES matches(id) ON DELETE CASCADE,
    match_date      VARCHAR(20),
    league          VARCHAR(50),
    home_team       VARCHAR(100),
    away_team       VARCHAR(100),
    full_score      VARCHAR(20),
    half_score      VARCHAR(20),
    result          VARCHAR(20),
    total_goals     INTEGER,
    statistics      TEXT,
    fetched_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_head_to_head_match ON head_to_head(match_id);

-- ============================================
-- 8. 近况记录表
-- ============================================
CREATE TABLE IF NOT EXISTS recent_form (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id        INTEGER NOT NULL REFERENCES matches(id) ON DELETE CASCADE,
    team_side       VARCHAR(10) NOT NULL,
    match_date      VARCHAR(20),
    league          VARCHAR(50),
    home_team       VARCHAR(100),
    away_team       VARCHAR(100),
    full_score      VARCHAR(20),
    half_score      VARCHAR(20),
    result          VARCHAR(20),
    winning_team    VARCHAR(20),
    fetched_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_recent_form_match ON recent_form(match_id);

-- ============================================
-- 9. 伤停信息表
-- ============================================
CREATE TABLE IF NOT EXISTS injury_suspension (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id        INTEGER NOT NULL REFERENCES matches(id) ON DELETE CASCADE,
    team_side       VARCHAR(10) NOT NULL,
    player_name     VARCHAR(100),
    player_number   VARCHAR(10),
    position        VARCHAR(50),
    is_injured      INTEGER DEFAULT 0,
    is_suspended    INTEGER DEFAULT 0,
    appearances     INTEGER,
    starts          INTEGER,
    fetched_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_injury_suspension_match ON injury_suspension(match_id);

-- ============================================
-- 10. 比赛综合分析数据表
-- ============================================
CREATE TABLE IF NOT EXISTS match_analysis (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id        INTEGER NOT NULL UNIQUE REFERENCES matches(id) ON DELETE CASCADE,
    support_rate    TEXT,
    odds_history    TEXT,
    standings       TEXT,
    future_matches  TEXT,
    top_players     TEXT,
    fetched_at      TEXT DEFAULT (datetime('now')),
    updated_at      TEXT DEFAULT (datetime('now'))
);

-- ============================================
-- 11. 预测记录表
-- ============================================
CREATE TABLE IF NOT EXISTS predictions (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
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
    is_correct          INTEGER,
    is_discovery        INTEGER DEFAULT 0,
    discovery_direction VARCHAR(20),
    discovery_ev        FLOAT,
    discovery_correct   INTEGER,
    created_at          TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_predictions_match ON predictions(match_id);
CREATE INDEX IF NOT EXISTS idx_predictions_model ON predictions(model_version);

-- ============================================
-- 12. 预测准确率统计表
-- ============================================
CREATE TABLE IF NOT EXISTS prediction_accuracy (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    model_version       VARCHAR(50) NOT NULL,
    date                TEXT NOT NULL,
    total_predictions   INTEGER DEFAULT 0,
    correct_predictions INTEGER DEFAULT 0,
    accuracy_rate       FLOAT DEFAULT 0.0,
    league              VARCHAR(50)
);

CREATE INDEX IF NOT EXISTS idx_prediction_accuracy_date ON prediction_accuracy(date);
CREATE INDEX IF NOT EXISTS idx_prediction_accuracy_model ON prediction_accuracy(model_version);

-- ============================================
-- 13. 预测分析完整记录表
-- ============================================
CREATE TABLE IF NOT EXISTS prediction_analysis (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id            INTEGER NOT NULL REFERENCES matches(id),
    created_at          TEXT DEFAULT (datetime('now')),
    model_version       VARCHAR(20) DEFAULT 'v2.0',
    league_code         VARCHAR(20),
    home_team           VARCHAR(100),
    away_team           VARCHAR(100),

    -- ELO因子
    elo_home            FLOAT,
    elo_away            FLOAT,
    elo_prob_home       FLOAT,
    elo_prob_draw       FLOAT,
    elo_prob_away       FLOAT,
    elo_prob_source     VARCHAR(50),

    -- 赔率因子
    odds_home           FLOAT,
    odds_draw           FLOAT,
    odds_away           FLOAT,
    odds_prob_home      FLOAT,
    odds_prob_draw      FLOAT,
    odds_prob_away      FLOAT,
    odds_prob_deviation FLOAT,

    -- 近况因子
    form_home_score     FLOAT,
    form_away_score     FLOAT,
    form_home_records   TEXT,
    form_away_records   TEXT,
    form_prob_home      FLOAT,
    form_prob_draw      FLOAT,
    form_prob_away      FLOAT,

    -- 交锋因子
    h2h_records         TEXT,
    h2h_home_wins       INTEGER,
    h2h_draws           INTEGER,
    h2h_away_wins       INTEGER,
    h2h_prob_home       FLOAT,
    h2h_prob_draw       FLOAT,
    h2h_prob_away       FLOAT,

    -- 伤停因子
    injury_home         TEXT,
    injury_away         TEXT,
    injury_home_penalty FLOAT,
    injury_away_penalty FLOAT,

    -- 联赛特性
    league_home_baseline  FLOAT,
    league_draw_baseline  FLOAT,
    league_away_baseline  FLOAT,
    league_home_advantage FLOAT,

    -- 因子权重
    weight_elo          FLOAT,
    weight_odds         FLOAT,
    weight_form         FLOAT,
    weight_h2h          FLOAT,
    weight_injury       FLOAT,
    weight_league       FLOAT,

    -- 最终预测结果
    final_prob_home     FLOAT,
    final_prob_draw     FLOAT,
    final_prob_away     FLOAT,

    -- 置信度
    confidence          FLOAT,
    prob_diff           FLOAT,
    factor_agreement    FLOAT,
    confidence_pass     INTEGER DEFAULT 0,

    -- 推荐结论
    recommendation      VARCHAR(100),
    recommendation_level VARCHAR(20),

    -- 价值发现
    is_discovery        INTEGER DEFAULT 0,
    discovery_direction VARCHAR(10),
    discovery_deviation FLOAT,
    discovery_odds      FLOAT,
    discovery_prob      FLOAT,

    -- 比分预测
    predicted_score     VARCHAR(10),
    predicted_home_goals FLOAT,
    predicted_away_goals FLOAT,
    over_2_5_prob       FLOAT,

    -- 赛果与命中
    actual_score_home   INTEGER,
    actual_score_away   INTEGER,
    actual_result       VARCHAR(10),
    is_correct          INTEGER DEFAULT NULL,
    analysis_updated_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_prediction_analysis_match ON prediction_analysis(match_id);

-- ============================================
-- 14. 投注单表
-- ============================================
CREATE TABLE IF NOT EXISTS bet_slips (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            VARCHAR(100),
    stake           FLOAT DEFAULT 10.0,
    unit_price      FLOAT DEFAULT 2.0,
    status          VARCHAR(20) DEFAULT 'pending',
    selections_count INTEGER DEFAULT 0,
    total_bets      INTEGER DEFAULT 1,
    value_bet_count INTEGER DEFAULT 0,
    total_odds      FLOAT,
    min_odds        FLOAT,
    max_odds        FLOAT,
    potential_win_min FLOAT,
    potential_win_max FLOAT,
    notes           TEXT,
    created_at      TEXT DEFAULT (datetime('now')),
    updated_at      TEXT DEFAULT (datetime('now'))
);

-- ============================================
-- 15. 投注选项表
-- ============================================
CREATE TABLE IF NOT EXISTS bet_selections (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    slip_id         INTEGER NOT NULL REFERENCES bet_slips(id) ON DELETE CASCADE,
    match_id        INTEGER NOT NULL REFERENCES matches(id),
    bet_type        VARCHAR(50) NOT NULL,
    odds            FLOAT NOT NULL,
    selection_group VARCHAR(50),
    is_value_bet    INTEGER DEFAULT 0,
    value_bet_ev    FLOAT,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_bet_selections_slip ON bet_selections(slip_id);
CREATE INDEX IF NOT EXISTS idx_bet_selections_match ON bet_selections(match_id);

-- ============================================
-- 16. 2串1投注记录表
-- ============================================
CREATE TABLE IF NOT EXISTS parlay_records (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    combo_id        VARCHAR(100) UNIQUE NOT NULL,
    combo_type      VARCHAR(20),
    total_odds      FLOAT NOT NULL,
    confidence      FLOAT NOT NULL,
    matches         TEXT NOT NULL,
    status          VARCHAR(20) DEFAULT 'pending',
    stake           FLOAT DEFAULT 1.0,
    profit          FLOAT DEFAULT 0.0,
    created_at      TEXT DEFAULT (datetime('now')),
    settled_at      TEXT,
    note            TEXT
);

CREATE INDEX IF NOT EXISTS idx_parlay_records_combo ON parlay_records(combo_id);
CREATE INDEX IF NOT EXISTS idx_parlay_records_status ON parlay_records(status);

-- ============================================
-- 启用外键约束
-- ============================================
PRAGMA foreign_keys = ON;

-- ============================================
-- 插入示例数据（可选）
-- ============================================
-- INSERT INTO teams (name, short_name, league, country, elo_rating) VALUES
-- ('曼联', 'MUN', '英超', '英格兰', 1750.0),
-- ('利物浦', 'LIV', '英超', '英格兰', 1850.0);
