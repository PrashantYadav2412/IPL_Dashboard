-- ============================================================================
-- 03_views_batting_bowling.sql
-- Oracle SQL Analytical Views for Batting, Bowling, Season Rankings & Power BI
-- Handles: Not-out innings (NULLIF), zero-ball innings, and rank ties.
-- ============================================================================

-- 1. Career Batting Leaderboard & Player Card View
CREATE OR REPLACE VIEW vw_player_career_batting AS
WITH career_agg AS (
    SELECT
        p.player_id,
        p.player_name,
        p.primary_role,
        COUNT(DISTINCT f.match_id)                                        AS matches,
        COUNT(*)                                                          AS innings,
        SUM(f.runs_scored)                                                AS runs,
        SUM(f.balls_faced)                                                AS balls_faced,
        SUM(f.is_dismissed)                                               AS outs,
        SUM(f.is_not_out)                                                 AS not_outs,
        MAX(f.runs_scored)                                                AS high_score,
        MAX(CASE WHEN f.runs_scored = (
            SELECT MAX(f2.runs_scored)
            FROM fact_player_match_batting f2
            WHERE f2.batter_id = f.batter_id
        ) AND f.is_not_out = 1 THEN 1 ELSE 0 END)                         AS high_score_not_out,
        SUM(CASE WHEN f.runs_scored >= 50 AND f.runs_scored < 100 THEN 1 ELSE 0 END) AS fifties,
        SUM(CASE WHEN f.runs_scored >= 100 THEN 1 ELSE 0 END)             AS hundreds,
        SUM(f.fours)                                                      AS fours,
        SUM(f.sixes)                                                      AS sixes,
        SUM(f.dot_balls_faced)                                            AS dot_balls_faced
    FROM fact_player_match_batting f
    JOIN dim_player p ON p.player_id = f.batter_id
    GROUP BY p.player_id, p.player_name, p.primary_role
)
SELECT
    player_id,
    player_name,
    primary_role,
    matches,
    innings,
    runs,
    balls_faced,
    outs,
    not_outs,
    high_score,
    CASE WHEN high_score_not_out = 1 THEN TO_CHAR(high_score) || '*' ELSE TO_CHAR(high_score) END AS high_score_display,
    ROUND(runs / NULLIF(outs, 0), 2)                                      AS batting_avg,
    ROUND((runs * 100.0) / NULLIF(balls_faced, 0), 2)                     AS strike_rate,
    ROUND(((fours * 4 + sixes * 6) * 100.0) / NULLIF(runs, 0), 2)         AS boundary_pct,
    ROUND((dot_balls_faced * 100.0) / NULLIF(balls_faced, 0), 2)          AS dot_ball_pct,
    fifties,
    hundreds,
    fours,
    sixes,
    RANK() OVER (ORDER BY runs DESC)                                      AS runs_rank,
    DENSE_RANK() OVER (ORDER BY runs DESC)                                AS runs_dense_rank,
    ROW_NUMBER() OVER (
        ORDER BY runs DESC,
                 ROUND(runs / NULLIF(outs, 0), 2) DESC NULLS LAST,
                 ROUND((runs * 100.0) / NULLIF(balls_faced, 0), 2) DESC NULLS LAST,
                 player_name ASC
    )                                                                     AS runs_tiebreak_rank
FROM career_agg;


-- 2. Season-Level Batting & Orange Cap Race View
CREATE OR REPLACE VIEW vw_player_season_batting AS
WITH season_agg AS (
    SELECT
        s.season_year,
        s.era_label,
        p.player_id,
        p.player_name,
        COUNT(DISTINCT f.match_id)                                        AS matches,
        COUNT(*)                                                          AS innings,
        SUM(f.runs_scored)                                                AS runs,
        SUM(f.balls_faced)                                                AS balls_faced,
        SUM(f.is_dismissed)                                               AS outs,
        SUM(f.is_not_out)                                                 AS not_outs,
        MAX(f.runs_scored)                                                AS high_score,
        SUM(CASE WHEN f.runs_scored >= 50 AND f.runs_scored < 100 THEN 1 ELSE 0 END) AS fifties,
        SUM(CASE WHEN f.runs_scored >= 100 THEN 1 ELSE 0 END)             AS hundreds,
        SUM(f.fours)                                                      AS fours,
        SUM(f.sixes)                                                      AS sixes
    FROM fact_player_match_batting f
    JOIN dim_season s ON s.season_id = f.season_id
    JOIN dim_player p ON p.player_id = f.batter_id
    GROUP BY s.season_year, s.era_label, p.player_id, p.player_name
)
SELECT
    season_year,
    era_label,
    player_id,
    player_name,
    matches,
    innings,
    runs,
    balls_faced,
    outs,
    not_outs,
    high_score,
    ROUND(runs / NULLIF(outs, 0), 2)                                      AS batting_avg,
    ROUND((runs * 100.0) / NULLIF(balls_faced, 0), 2)                     AS strike_rate,
    fifties,
    hundreds,
    fours,
    sixes,
    RANK() OVER (PARTITION BY season_year ORDER BY runs DESC)             AS season_runs_rank,
    DENSE_RANK() OVER (PARTITION BY season_year ORDER BY runs DESC)       AS season_runs_dense_rank,
    ROW_NUMBER() OVER (
        PARTITION BY season_year
        ORDER BY runs DESC,
                 ROUND(runs / NULLIF(outs, 0), 2) DESC NULLS LAST,
                 ROUND((runs * 100.0) / NULLIF(balls_faced, 0), 2) DESC NULLS LAST,
                 player_name ASC
    )                                                                     AS season_runs_tiebreak_rank
FROM season_agg;


-- 3. Career Bowling Leaderboard & Player Card View
CREATE OR REPLACE VIEW vw_player_career_bowling AS
WITH career_bowl AS (
    SELECT
        p.player_id,
        p.player_name,
        COUNT(DISTINCT f.match_id)                                        AS matches,
        COUNT(*)                                                          AS innings,
        SUM(f.legal_balls)                                                AS legal_balls,
        SUM(f.runs_conceded)                                              AS runs_conceded,
        SUM(f.wickets_taken)                                              AS wickets,
        SUM(f.dot_balls_bowled)                                           AS dot_balls_bowled,
        SUM(f.wides_count)                                                AS wides,
        SUM(f.noballs_count)                                              AS noballs,
        SUM(f.is_3w_haul)                                                 AS hauls_3w,
        SUM(f.is_4w_haul)                                                 AS hauls_4w,
        SUM(f.is_5w_haul)                                                 AS hauls_5w
    FROM fact_player_match_bowling f
    JOIN dim_player p ON p.player_id = f.bowler_id
    GROUP BY p.player_id, p.player_name
)
SELECT
    player_id,
    player_name,
    matches,
    innings,
    legal_balls,
    TRUNC(legal_balls / 6) + (MOD(legal_balls, 6) / 10.0)                 AS overs_display,
    runs_conceded,
    wickets,
    ROUND(runs_conceded / NULLIF(legal_balls / 6.0, 0), 2)                AS economy_rate,
    ROUND(runs_conceded / NULLIF(wickets, 0), 2)                          AS bowling_avg,
    ROUND(legal_balls / NULLIF(wickets, 0), 2)                            AS bowling_sr,
    ROUND((dot_balls_bowled * 100.0) / NULLIF(legal_balls, 0), 2)         AS dot_ball_pct,
    hauls_3w,
    hauls_4w,
    hauls_5w,
    RANK() OVER (ORDER BY wickets DESC)                                   AS wickets_rank,
    DENSE_RANK() OVER (ORDER BY wickets DESC)                             AS wickets_dense_rank,
    ROW_NUMBER() OVER (
        ORDER BY wickets DESC,
                 ROUND(runs_conceded / NULLIF(legal_balls / 6.0, 0), 2) ASC NULLS LAST,
                 ROUND(legal_balls / NULLIF(wickets, 0), 2) ASC NULLS LAST,
                 player_name ASC
    )                                                                     AS wickets_tiebreak_rank
FROM career_bowl;


-- 4. Season-Level Bowling & Purple Cap Race View
CREATE OR REPLACE VIEW vw_player_season_bowling AS
WITH season_bowl AS (
    SELECT
        s.season_year,
        p.player_id,
        p.player_name,
        COUNT(DISTINCT f.match_id)                                        AS matches,
        COUNT(*)                                                          AS innings,
        SUM(f.legal_balls)                                                AS legal_balls,
        SUM(f.runs_conceded)                                              AS runs_conceded,
        SUM(f.wickets_taken)                                              AS wickets,
        SUM(f.dot_balls_bowled)                                           AS dot_balls_bowled
    FROM fact_player_match_bowling f
    JOIN dim_season s ON s.season_id = f.season_id
    JOIN dim_player p ON p.player_id = f.bowler_id
    GROUP BY s.season_year, p.player_id, p.player_name
)
SELECT
    season_year,
    player_id,
    player_name,
    matches,
    innings,
    legal_balls,
    TRUNC(legal_balls / 6) + (MOD(legal_balls, 6) / 10.0)                 AS overs_display,
    runs_conceded,
    wickets,
    ROUND(runs_conceded / NULLIF(legal_balls / 6.0, 0), 2)                AS economy_rate,
    ROUND(runs_conceded / NULLIF(wickets, 0), 2)                          AS bowling_avg,
    ROUND(legal_balls / NULLIF(wickets, 0), 2)                            AS bowling_sr,
    RANK() OVER (PARTITION BY season_year ORDER BY wickets DESC)          AS season_wickets_rank,
    DENSE_RANK() OVER (PARTITION BY season_year ORDER BY wickets DESC)    AS season_wickets_dense_rank,
    ROW_NUMBER() OVER (
        PARTITION BY season_year
        ORDER BY wickets DESC,
                 ROUND(runs_conceded / NULLIF(legal_balls / 6.0, 0), 2) ASC NULLS LAST,
                 ROUND(legal_balls / NULLIF(wickets, 0), 2) ASC NULLS LAST,
                 player_name ASC
    )                                                                     AS season_wickets_tiebreak_rank
FROM season_bowl;


-- 5. Phase-Wise Batting & Bowling Breakdown View (Powerplay / Middle / Death)
CREATE OR REPLACE VIEW vw_phase_performance AS
SELECT
    p.player_id,
    p.player_name,
    'Batting'                                                             AS discipline,
    d.match_phase,
    SUM(d.batsman_run)                                                    AS runs,
    SUM(d.is_legal_bat_ball)                                              AS balls,
    SUM(d.is_batter_dismissed)                                            AS outs_or_wkts,
    ROUND((SUM(d.batsman_run) * 100.0) / NULLIF(SUM(d.is_legal_bat_ball), 0), 2) AS strike_rate_or_econ,
    SUM(d.is_four)                                                        AS fours,
    SUM(d.is_six)                                                         AS sixes
FROM fact_deliveries d
JOIN dim_player p ON p.player_id = d.batter_id
WHERE d.is_super_over = 0
GROUP BY p.player_id, p.player_name, d.match_phase
UNION ALL
SELECT
    p.player_id,
    p.player_name,
    'Bowling'                                                             AS discipline,
    d.match_phase,
    SUM(d.bowler_conceded_run)                                            AS runs,
    SUM(d.is_legal_bowl_ball)                                             AS balls,
    SUM(d.is_bowler_wicket)                                               AS outs_or_wkts,
    ROUND(SUM(d.bowler_conceded_run) / NULLIF(SUM(d.is_legal_bowl_ball) / 6.0, 0), 2) AS strike_rate_or_econ,
    0                                                                     AS fours,
    0                                                                     AS sixes
FROM fact_deliveries d
JOIN dim_player p ON p.player_id = d.bowler_id
WHERE d.is_super_over = 0
GROUP BY p.player_id, p.player_name, d.match_phase;
