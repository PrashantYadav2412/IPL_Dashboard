"""
Execute SQLite-compatible equivalents of Oracle SQL views and analytical queries
against data/processed/ipl_analytics.db to verify ranking, tie-breaking,
not-out handling, zero-ball edge cases, and 5-player totals.
"""
import sqlite3
from pathlib import Path
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DB_PATH = ROOT_DIR / "data" / "processed" / "ipl_analytics.db"


VIEWS_SQL = """
CREATE VIEW IF NOT EXISTS vw_player_career_batting AS
WITH career_agg AS (
    SELECT
        p.player_id,
        p.player_name,
        p.primary_role,
        COUNT(DISTINCT f.match_id) AS matches,
        COUNT(*) AS innings,
        SUM(f.runs_scored) AS runs,
        SUM(f.balls_faced) AS balls_faced,
        SUM(f.is_dismissed) AS outs,
        SUM(f.is_not_out) AS not_outs,
        MAX(f.runs_scored) AS high_score,
        SUM(CASE WHEN f.runs_scored >= 50 AND f.runs_scored < 100 THEN 1 ELSE 0 END) AS fifties,
        SUM(CASE WHEN f.runs_scored >= 100 THEN 1 ELSE 0 END) AS hundreds,
        SUM(f.fours) AS fours,
        SUM(f.sixes) AS sixes,
        SUM(f.dot_balls_faced) AS dot_balls_faced
    FROM fact_player_match_batting f
    JOIN dim_player p ON p.player_id = f.batter_id
    GROUP BY p.player_id, p.player_name, p.primary_role
)
SELECT
    *,
    ROUND(runs * 1.0 / NULLIF(outs, 0), 2) AS batting_avg,
    ROUND(runs * 100.0 / NULLIF(balls_faced, 0), 2) AS strike_rate,
    RANK() OVER (ORDER BY runs DESC) AS runs_rank,
    DENSE_RANK() OVER (ORDER BY runs DESC) AS runs_dense_rank
FROM career_agg;

CREATE VIEW IF NOT EXISTS vw_player_season_batting AS
WITH season_agg AS (
    SELECT
        s.season_year,
        p.player_id,
        p.player_name,
        COUNT(DISTINCT f.match_id) AS matches,
        COUNT(*) AS innings,
        SUM(f.runs_scored) AS runs,
        SUM(f.balls_faced) AS balls_faced,
        SUM(f.is_dismissed) AS outs,
        SUM(f.is_not_out) AS not_outs,
        MAX(f.runs_scored) AS high_score,
        SUM(CASE WHEN f.runs_scored >= 50 AND f.runs_scored < 100 THEN 1 ELSE 0 END) AS fifties,
        SUM(CASE WHEN f.runs_scored >= 100 THEN 1 ELSE 0 END) AS hundreds,
        SUM(f.fours) AS fours,
        SUM(f.sixes) AS sixes
    FROM fact_player_match_batting f
    JOIN dim_season s ON s.season_id = f.season_id
    JOIN dim_player p ON p.player_id = f.batter_id
    GROUP BY s.season_year, p.player_id, p.player_name
)
SELECT
    *,
    ROUND(runs * 1.0 / NULLIF(outs, 0), 2) AS batting_avg,
    ROUND(runs * 100.0 / NULLIF(balls_faced, 0), 2) AS strike_rate,
    RANK() OVER (PARTITION BY season_year ORDER BY runs DESC) AS season_runs_rank,
    DENSE_RANK() OVER (PARTITION BY season_year ORDER BY runs DESC) AS season_runs_dense_rank
FROM season_agg;

CREATE VIEW IF NOT EXISTS vw_player_career_bowling AS
WITH career_bowl AS (
    SELECT
        p.player_id,
        p.player_name,
        COUNT(DISTINCT f.match_id) AS matches,
        COUNT(*) AS innings,
        SUM(f.legal_balls) AS legal_balls,
        SUM(f.runs_conceded) AS runs_conceded,
        SUM(f.wickets_taken) AS wickets,
        SUM(f.dot_balls_bowled) AS dot_balls_bowled,
        SUM(f.is_3w_haul) AS hauls_3w,
        SUM(f.is_4w_haul) AS hauls_4w,
        SUM(f.is_5w_haul) AS hauls_5w
    FROM fact_player_match_bowling f
    JOIN dim_player p ON p.player_id = f.bowler_id
    GROUP BY p.player_id, p.player_name
)
SELECT
    *,
    (legal_balls / 6) + ((legal_balls % 6) / 10.0) AS overs_display,
    ROUND(runs_conceded * 1.0 / NULLIF(legal_balls / 6.0, 0), 2) AS economy_rate,
    ROUND(runs_conceded * 1.0 / NULLIF(wickets, 0), 2) AS bowling_avg,
    ROUND(legal_balls * 1.0 / NULLIF(wickets, 0), 2) AS bowling_sr,
    RANK() OVER (ORDER BY wickets DESC) AS wickets_rank,
    DENSE_RANK() OVER (ORDER BY wickets DESC) AS wickets_dense_rank
FROM career_bowl;

CREATE VIEW IF NOT EXISTS vw_player_season_bowling AS
WITH season_bowl AS (
    SELECT
        s.season_year,
        p.player_id,
        p.player_name,
        COUNT(DISTINCT f.match_id) AS matches,
        COUNT(*) AS innings,
        SUM(f.legal_balls) AS legal_balls,
        SUM(f.runs_conceded) AS runs_conceded,
        SUM(f.wickets_taken) AS wickets
    FROM fact_player_match_bowling f
    JOIN dim_season s ON s.season_id = f.season_id
    JOIN dim_player p ON p.player_id = f.bowler_id
    GROUP BY s.season_year, p.player_id, p.player_name
)
SELECT
    *,
    ROUND(runs_conceded * 1.0 / NULLIF(legal_balls / 6.0, 0), 2) AS economy_rate,
    ROUND(runs_conceded * 1.0 / NULLIF(wickets, 0), 2) AS bowling_avg,
    RANK() OVER (PARTITION BY season_year ORDER BY wickets DESC) AS season_wickets_rank,
    DENSE_RANK() OVER (PARTITION BY season_year ORDER BY wickets DESC) AS season_wickets_dense_rank
FROM season_bowl;
"""


def main():
    with sqlite3.connect(DB_PATH) as conn:
        for view in ["vw_player_career_batting", "vw_player_season_batting", "vw_player_career_bowling", "vw_player_season_bowling"]:
            conn.execute(f"DROP VIEW IF EXISTS {view};")
        conn.executescript(VIEWS_SQL)

        print("=== 1. Top 5 Batters Verification ===")
        q_bat = """
        SELECT player_name, matches, innings, runs, outs, not_outs, balls_faced,
               high_score, batting_avg, strike_rate, hundreds, fifties, fours, sixes, runs_rank
        FROM vw_player_career_batting
        WHERE player_name IN ('V Kohli', 'RG Sharma', 'S Dhawan', 'DA Warner', 'SK Raina')
        ORDER BY runs DESC;
        """
        print(pd.read_sql_query(q_bat, conn).to_string(index=False))

        print("\n=== 2. Top 5 Bowlers Verification (Note Tied Rank #5!) ===")
        q_bowl = """
        SELECT player_name, matches, innings, overs_display, runs_conceded, wickets,
               economy_rate, bowling_avg, bowling_sr, wickets_rank, wickets_dense_rank
        FROM vw_player_career_bowling
        WHERE player_name IN ('YS Chahal', 'B Kumar', 'SP Narine', 'JJ Bumrah', 'R Ashwin')
        ORDER BY wickets DESC, economy_rate ASC;
        """
        print(pd.read_sql_query(q_bowl, conn).to_string(index=False))

        print("\n=== 3. Season Top Performers (Orange & Purple Cap 2008-2026) ===")
        q_season = """
        SELECT b.season_year, b.player_name AS orange_cap, b.runs AS top_runs,
               w.player_name AS purple_cap, w.wickets AS top_wickets, w.season_wickets_rank
        FROM vw_player_season_batting b
        JOIN vw_player_season_bowling w ON w.season_year = b.season_year
        WHERE b.season_runs_rank = 1 AND w.season_wickets_rank = 1
        ORDER BY b.season_year DESC;
        """
        print(pd.read_sql_query(q_season, conn).to_string(index=False))

        print("\n=== 4. Tied Rank Example (Season Purple Cap Ties & Top-3 Ties) ===")
        q_ties = """
        SELECT season_year, player_name, wickets, economy_rate, season_wickets_rank
        FROM vw_player_season_bowling
        WHERE season_wickets_rank = 1
          AND season_year IN (
              SELECT season_year FROM vw_player_season_bowling
              WHERE season_wickets_rank = 1
              GROUP BY season_year HAVING COUNT(*) > 1
          );
        """
        print(pd.read_sql_query(q_ties, conn).to_string(index=False))

        print("\n=== 5. Zero-Ball / Undefeated Edge Cases ===")
        q_edge = """
        SELECT
            (SELECT COUNT(*) FROM vw_player_career_batting WHERE outs = 0 AND batting_avg IS NULL) AS undefeated_null_avg,
            (SELECT COUNT(*) FROM vw_player_career_batting WHERE balls_faced = 0 AND strike_rate IS NULL) AS zeroball_null_sr,
            (SELECT COUNT(*) FROM vw_player_career_bowling WHERE wickets = 0 AND bowling_avg IS NULL) AS zerowkt_null_avg;
        """
        print(pd.read_sql_query(q_edge, conn).to_string(index=False))


if __name__ == "__main__":
    main()
