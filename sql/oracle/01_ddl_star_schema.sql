-- ============================================================================
-- 01_ddl_star_schema.sql
-- Oracle SQL DDL (Oracle 19c / 21c / 23ai) for IPL Player Performance Warehouse
-- Star Schema: 5 Conformed Dimensions + 3 Multi-Grain Fact Tables + Indexes
-- ============================================================================

-- Optional clean drop order (uncomment if re-creating from scratch)
/*
DROP TABLE fact_player_match_bowling CASCADE CONSTRAINTS;
DROP TABLE fact_player_match_batting CASCADE CONSTRAINTS;
DROP TABLE fact_deliveries CASCADE CONSTRAINTS;
DROP TABLE dim_match CASCADE CONSTRAINTS;
DROP TABLE dim_player CASCADE CONSTRAINTS;
DROP TABLE dim_venue CASCADE CONSTRAINTS;
DROP TABLE dim_team CASCADE CONSTRAINTS;
DROP TABLE dim_season CASCADE CONSTRAINTS;
*/

-- ----------------------------------------------------------------------------
-- 1. DIMENSION TABLES
-- ----------------------------------------------------------------------------

CREATE TABLE dim_season (
    season_id          NUMBER(10)     NOT NULL,
    season_year        NUMBER(4)      NOT NULL,
    era_label          VARCHAR2(30)   NOT NULL,
    total_matches      NUMBER(5)      NOT NULL,
    orange_cap_player  VARCHAR2(120),
    purple_cap_player  VARCHAR2(120),
    CONSTRAINT pk_dim_season PRIMARY KEY (season_id),
    CONSTRAINT uk_dim_season_year UNIQUE (season_year)
);

CREATE TABLE dim_team (
    team_id            NUMBER(10)     NOT NULL,
    team_canonical     VARCHAR2(80)   NOT NULL,
    team_short         VARCHAR2(10)   NOT NULL,
    is_active          NUMBER(1)      NOT NULL CHECK (is_active IN (0, 1)),
    legacy_names       VARCHAR2(250),
    CONSTRAINT pk_dim_team PRIMARY KEY (team_id),
    CONSTRAINT uk_dim_team_name UNIQUE (team_canonical)
);

CREATE TABLE dim_venue (
    venue_id            NUMBER(10)     NOT NULL,
    venue_canonical     VARCHAR2(150)  NOT NULL,
    city_clean          VARCHAR2(80)   NOT NULL,
    country             VARCHAR2(60)   NOT NULL,
    raw_variants_count  NUMBER(3)      DEFAULT 1 NOT NULL,
    CONSTRAINT pk_dim_venue PRIMARY KEY (venue_id),
    CONSTRAINT uk_dim_venue_name UNIQUE (venue_canonical)
);

CREATE TABLE dim_player (
    player_id          NUMBER(10)     NOT NULL,
    player_name        VARCHAR2(120)  NOT NULL,
    primary_role       VARCHAR2(30)   NOT NULL,
    first_season       NUMBER(4),
    last_season        NUMBER(4),
    CONSTRAINT pk_dim_player PRIMARY KEY (player_id),
    CONSTRAINT uk_dim_player_name UNIQUE (player_name)
);

CREATE TABLE dim_match (
    match_id           NUMBER(12)     NOT NULL,
    season_id          NUMBER(10)     NOT NULL,
    season_year        NUMBER(4)      NOT NULL,
    match_date         DATE           NOT NULL,
    venue_id           NUMBER(10)     NOT NULL,
    team1_id           NUMBER(10)     NOT NULL,
    team2_id           NUMBER(10)     NOT NULL,
    toss_winner_id     NUMBER(10),
    toss_decision      VARCHAR2(15),
    result_type        VARCHAR2(20)   NOT NULL,
    winner_team_id     NUMBER(10),
    is_super_over_tie  NUMBER(1)      DEFAULT 0 NOT NULL CHECK (is_super_over_tie IN (0, 1)),
    player_of_match_id NUMBER(10),
    match_label        VARCHAR2(100)  NOT NULL,
    CONSTRAINT pk_dim_match PRIMARY KEY (match_id),
    CONSTRAINT fk_match_season FOREIGN KEY (season_id) REFERENCES dim_season (season_id),
    CONSTRAINT fk_match_venue FOREIGN KEY (venue_id) REFERENCES dim_venue (venue_id),
    CONSTRAINT fk_match_team1 FOREIGN KEY (team1_id) REFERENCES dim_team (team_id),
    CONSTRAINT fk_match_team2 FOREIGN KEY (team2_id) REFERENCES dim_team (team_id),
    CONSTRAINT fk_match_winner FOREIGN KEY (winner_team_id) REFERENCES dim_team (team_id),
    CONSTRAINT fk_match_pom FOREIGN KEY (player_of_match_id) REFERENCES dim_player (player_id)
);

-- ----------------------------------------------------------------------------
-- 2. FACT TABLES
-- ----------------------------------------------------------------------------

CREATE TABLE fact_deliveries (
    delivery_id          NUMBER(12)    NOT NULL,
    match_id             NUMBER(12)    NOT NULL,
    season_id            NUMBER(10)    NOT NULL,
    innings_no           NUMBER(2)     NOT NULL,
    over_num             NUMBER(2)     NOT NULL,
    ball_num             NUMBER(2)     NOT NULL,
    match_phase          VARCHAR2(15)  NOT NULL CHECK (match_phase IN ('Powerplay', 'Middle', 'Death')),
    batter_id            NUMBER(10)    NOT NULL,
    bowler_id            NUMBER(10)    NOT NULL,
    non_striker_id       NUMBER(10)    NOT NULL,
    batting_team_id      NUMBER(10)    NOT NULL,
    bowling_team_id      NUMBER(10)    NOT NULL,
    extra_type           VARCHAR2(30),
    batsman_run          NUMBER(2)     NOT NULL,
    extras_run           NUMBER(2)     NOT NULL,
    total_run            NUMBER(2)     NOT NULL,
    bowler_conceded_run  NUMBER(2)     NOT NULL,
    is_legal_bat_ball    NUMBER(1)     NOT NULL CHECK (is_legal_bat_ball IN (0, 1)),
    is_legal_bowl_ball   NUMBER(1)     NOT NULL CHECK (is_legal_bowl_ball IN (0, 1)),
    is_wide              NUMBER(1)     NOT NULL CHECK (is_wide IN (0, 1)),
    is_noball            NUMBER(1)     NOT NULL CHECK (is_noball IN (0, 1)),
    is_four              NUMBER(1)     NOT NULL CHECK (is_four IN (0, 1)),
    is_six               NUMBER(1)     NOT NULL CHECK (is_six IN (0, 1)),
    is_batter_dismissed  NUMBER(1)     NOT NULL CHECK (is_batter_dismissed IN (0, 1)),
    is_bowler_wicket     NUMBER(1)     NOT NULL CHECK (is_bowler_wicket IN (0, 1)),
    is_super_over        NUMBER(1)     NOT NULL CHECK (is_super_over IN (0, 1)),
    player_out_id        NUMBER(10),
    dismissal_kind       VARCHAR2(30),
    CONSTRAINT pk_fact_deliveries PRIMARY KEY (delivery_id),
    CONSTRAINT fk_deliv_match FOREIGN KEY (match_id) REFERENCES dim_match (match_id),
    CONSTRAINT fk_deliv_season FOREIGN KEY (season_id) REFERENCES dim_season (season_id),
    CONSTRAINT fk_deliv_batter FOREIGN KEY (batter_id) REFERENCES dim_player (player_id),
    CONSTRAINT fk_deliv_bowler FOREIGN KEY (bowler_id) REFERENCES dim_player (player_id),
    CONSTRAINT fk_deliv_non_striker FOREIGN KEY (non_striker_id) REFERENCES dim_player (player_id),
    CONSTRAINT fk_deliv_bat_team FOREIGN KEY (batting_team_id) REFERENCES dim_team (team_id),
    CONSTRAINT fk_deliv_bowl_team FOREIGN KEY (bowling_team_id) REFERENCES dim_team (team_id),
    CONSTRAINT fk_deliv_player_out FOREIGN KEY (player_out_id) REFERENCES dim_player (player_id)
);

CREATE TABLE fact_player_match_batting (
    match_id          NUMBER(12)    NOT NULL,
    innings_no        NUMBER(2)     NOT NULL,
    batter_id         NUMBER(10)    NOT NULL,
    season_id         NUMBER(10)    NOT NULL,
    batting_team_id   NUMBER(10)    NOT NULL,
    opponent_team_id  NUMBER(10)    NOT NULL,
    runs_scored       NUMBER(4)     NOT NULL,
    balls_faced       NUMBER(4)     NOT NULL,
    fours             NUMBER(3)     NOT NULL,
    sixes             NUMBER(3)     NOT NULL,
    dot_balls_faced   NUMBER(4)     NOT NULL,
    raw_deliveries    NUMBER(4)     NOT NULL,
    is_dismissed      NUMBER(1)     NOT NULL CHECK (is_dismissed IN (0, 1)),
    is_not_out        NUMBER(1)     NOT NULL CHECK (is_not_out IN (0, 1)),
    dismissal_kind    VARCHAR2(30),
    CONSTRAINT pk_fact_pm_bat PRIMARY KEY (match_id, innings_no, batter_id),
    CONSTRAINT fk_pmbat_match FOREIGN KEY (match_id) REFERENCES dim_match (match_id),
    CONSTRAINT fk_pmbat_batter FOREIGN KEY (batter_id) REFERENCES dim_player (player_id),
    CONSTRAINT fk_pmbat_season FOREIGN KEY (season_id) REFERENCES dim_season (season_id),
    CONSTRAINT fk_pmbat_team FOREIGN KEY (batting_team_id) REFERENCES dim_team (team_id),
    CONSTRAINT fk_pmbat_opp FOREIGN KEY (opponent_team_id) REFERENCES dim_team (team_id)
);

CREATE TABLE fact_player_match_bowling (
    match_id          NUMBER(12)    NOT NULL,
    innings_no        NUMBER(2)     NOT NULL,
    bowler_id         NUMBER(10)    NOT NULL,
    season_id         NUMBER(10)    NOT NULL,
    bowling_team_id   NUMBER(10)    NOT NULL,
    opponent_team_id  NUMBER(10)    NOT NULL,
    legal_balls       NUMBER(4)     NOT NULL,
    runs_conceded     NUMBER(4)     NOT NULL,
    wickets_taken     NUMBER(2)     NOT NULL,
    dot_balls_bowled  NUMBER(4)     NOT NULL,
    wides_count       NUMBER(3)     NOT NULL,
    noballs_count     NUMBER(3)     NOT NULL,
    is_3w_haul        NUMBER(1)     NOT NULL CHECK (is_3w_haul IN (0, 1)),
    is_4w_haul        NUMBER(1)     NOT NULL CHECK (is_4w_haul IN (0, 1)),
    is_5w_haul        NUMBER(1)     NOT NULL CHECK (is_5w_haul IN (0, 1)),
    CONSTRAINT pk_fact_pm_bowl PRIMARY KEY (match_id, innings_no, bowler_id),
    CONSTRAINT fk_pmbowl_match FOREIGN KEY (match_id) REFERENCES dim_match (match_id),
    CONSTRAINT fk_pmbowl_bowler FOREIGN KEY (bowler_id) REFERENCES dim_player (player_id),
    CONSTRAINT fk_pmbowl_season FOREIGN KEY (season_id) REFERENCES dim_season (season_id),
    CONSTRAINT fk_pmbowl_team FOREIGN KEY (bowling_team_id) REFERENCES dim_team (team_id),
    CONSTRAINT fk_pmbowl_opp FOREIGN KEY (opponent_team_id) REFERENCES dim_team (team_id)
);

-- ----------------------------------------------------------------------------
-- 3. ANALYTICAL INDEXES
-- ----------------------------------------------------------------------------
CREATE INDEX idx_deliv_match_inn ON fact_deliveries (match_id, innings_no);
CREATE INDEX idx_deliv_batter_season ON fact_deliveries (batter_id, season_id, match_phase);
CREATE INDEX idx_deliv_bowler_season ON fact_deliveries (bowler_id, season_id, match_phase);
CREATE INDEX idx_pmbat_batter_season ON fact_player_match_batting (batter_id, season_id);
CREATE INDEX idx_pmbowl_bowler_season ON fact_player_match_bowling (bowler_id, season_id);
CREATE INDEX idx_match_season_venue ON dim_match (season_id, venue_id);
