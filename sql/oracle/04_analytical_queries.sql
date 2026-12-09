-- ============================================================================
-- 04_analytical_queries.sql
-- Oracle SQL Verification, Ranking, Edge-Case & Comparison Queries
-- ============================================================================

-- Q1: 5-Player Official Verification (Batting)
SELECT
    player_name,
    matches,
    innings,
    runs,
    outs,
    not_outs,
    balls_faced,
    high_score_display,
    batting_avg,
    strike_rate,
    hundreds,
    fifties,
    fours,
    sixes,
    runs_rank
FROM vw_player_career_batting
WHERE player_name IN ('V Kohli', 'RG Sharma', 'S Dhawan', 'DA Warner', 'SK Raina')
ORDER BY runs DESC;

-- Q2: 5-Player Official Verification (Bowling) — demonstrates tied Rank #5!
SELECT
    player_name,
    matches,
    innings,
    overs_display,
    runs_conceded,
    wickets,
    economy_rate,
    bowling_avg,
    bowling_sr,
    wickets_rank,
    wickets_dense_rank,
    wickets_tiebreak_rank
FROM vw_player_career_bowling
WHERE player_name IN ('YS Chahal', 'B Kumar', 'SP Narine', 'JJ Bumrah', 'R Ashwin')
ORDER BY wickets_tiebreak_rank ASC;

-- Q3: Top Performers by Season (Orange Cap & Purple Cap per Year, including Ties)
SELECT
    b.season_year,
    b.player_name      AS orange_cap_batter,
    b.runs             AS top_runs,
    b.batting_avg,
    b.strike_rate,
    b.season_runs_rank,
    w.player_name      AS purple_cap_bowler,
    w.wickets          AS top_wickets,
    w.economy_rate,
    w.season_wickets_rank
FROM vw_player_season_batting b
JOIN vw_player_season_bowling w
  ON w.season_year = b.season_year
WHERE b.season_runs_rank = 1
  AND w.season_wickets_rank = 1
ORDER BY b.season_year DESC;

-- Q4: Edge Case Check 1 — Undefeated Batters (Not-Out Innings Only -> NULL Avg)
SELECT
    player_name,
    innings,
    runs,
    outs,
    not_outs,
    batting_avg,
    strike_rate
FROM vw_player_career_batting
WHERE outs = 0
  AND runs > 0
ORDER BY runs DESC
FETCH FIRST 15 ROWS ONLY;

-- Q5: Edge Case Check 2 — Zero Legal-Ball / Non-Striker Dismissals (NULL Strike Rate)
SELECT
    p.player_name,
    m.match_date,
    f.innings_no,
    f.runs_scored,
    f.balls_faced,
    f.raw_deliveries,
    f.is_dismissed,
    f.dismissal_kind
FROM fact_player_match_batting f
JOIN dim_player p ON p.player_id = f.batter_id
JOIN dim_match m  ON m.match_id  = f.match_id
WHERE f.balls_faced = 0
ORDER BY m.match_date DESC
FETCH FIRST 20 ROWS ONLY;

-- Q6: Edge Case Check 3 — Ties in Season Rank (Seasons with Shared Top-3 Ranks)
SELECT
    season_year,
    player_name,
    runs,
    batting_avg,
    strike_rate,
    season_runs_rank,
    season_runs_dense_rank,
    season_runs_tiebreak_rank
FROM vw_player_season_batting
WHERE season_runs_rank <= 5
  AND season_year IN (
      SELECT season_year
      FROM vw_player_season_batting
      WHERE season_runs_rank <= 5
      GROUP BY season_year, season_runs_rank
      HAVING COUNT(*) > 1
  )
ORDER BY season_year DESC, season_runs_tiebreak_rank ASC;

-- Q7: Player Comparison Query (e.g., V Kohli vs RG Sharma Across Phases)
SELECT
    player_name,
    match_phase,
    runs,
    balls,
    outs_or_wkts     AS dismissals,
    strike_rate_or_econ AS strike_rate,
    fours,
    sixes
FROM vw_phase_performance
WHERE discipline = 'Batting'
  AND player_name IN ('V Kohli', 'RG Sharma')
ORDER BY match_phase, player_name;
