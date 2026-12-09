"""
Export a compact, self-contained JSON dataset from data/processed/ipl_analytics.db
for the interactive IPL Performance Dashboard (dashboard/ipl_dashboard.html).
"""
import json
import sqlite3
from pathlib import Path
import pandas as pd


ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
DASH_DIR = ROOT / "dashboard"
DB_PATH = PROC / "ipl_analytics.db"


def main():
    DASH_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        seasons = pd.read_sql_query("SELECT * FROM dim_season ORDER BY season_year", conn).to_dict("records")
        teams = pd.read_sql_query("SELECT * FROM dim_team ORDER BY team_canonical", conn).to_dict("records")
        venues = pd.read_sql_query("SELECT * FROM dim_venue ORDER BY venue_canonical", conn).to_dict("records")

        matches = pd.read_sql_query("""
            SELECT m.match_id, m.season_year, m.match_date, m.match_label,
                   v.venue_canonical AS venue, v.city_clean AS city,
                   t1.team_canonical AS team1, t2.team_canonical AS team2,
                   tw.team_canonical AS winner, m.result_type, m.is_super_over_tie,
                   p.player_name AS player_of_match
            FROM dim_match m
            JOIN dim_venue v ON v.venue_id = m.venue_id
            JOIN dim_team t1 ON t1.team_id = m.team1_id
            JOIN dim_team t2 ON t2.team_id = m.team2_id
            LEFT JOIN dim_team tw ON tw.team_id = m.winner_team_id
            LEFT JOIN dim_player p ON p.player_id = m.player_of_match_id
            ORDER BY m.match_date DESC, m.match_id DESC
        """, conn).to_dict("records")

        # Player-season batting (with canonical team list)
        season_bat = pd.read_sql_query("""
            SELECT s.season_year, p.player_name, t.team_canonical AS team,
                   COUNT(DISTINCT f.match_id) AS matches,
                   COUNT(*) AS innings,
                   SUM(f.runs_scored) AS runs,
                   SUM(f.balls_faced) AS balls,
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
            JOIN dim_team t ON t.team_id = f.batting_team_id
            GROUP BY s.season_year, p.player_name, t.team_canonical
        """, conn).to_dict("records")

        season_bowl = pd.read_sql_query("""
            SELECT s.season_year, p.player_name, t.team_canonical AS team,
                   COUNT(DISTINCT f.match_id) AS matches,
                   COUNT(*) AS innings,
                   SUM(f.legal_balls) AS legal_balls,
                   SUM(f.runs_conceded) AS runs_conceded,
                   SUM(f.wickets_taken) AS wickets,
                   SUM(f.is_3w_haul) AS hauls_3w,
                   SUM(f.is_4w_haul) AS hauls_4w,
                   SUM(f.is_5w_haul) AS hauls_5w
            FROM fact_player_match_bowling f
            JOIN dim_season s ON s.season_id = f.season_id
            JOIN dim_player p ON p.player_id = f.bowler_id
            JOIN dim_team t ON t.team_id = f.bowling_team_id
            GROUP BY s.season_year, p.player_name, t.team_canonical
        """, conn).to_dict("records")

        # Phase-wise stats per player
        phase_stats = pd.read_sql_query("""
            SELECT p.player_name, 'Batting' AS disc, d.match_phase AS phase,
                   SUM(d.batsman_run) AS runs, SUM(d.is_legal_bat_ball) AS balls,
                   SUM(d.is_batter_dismissed) AS outs_wkts
            FROM fact_deliveries d
            JOIN dim_player p ON p.player_id = d.batter_id
            WHERE d.is_super_over = 0
            GROUP BY p.player_name, d.match_phase
            UNION ALL
            SELECT p.player_name, 'Bowling' AS disc, d.match_phase AS phase,
                   SUM(d.bowler_conceded_run) AS runs, SUM(d.is_legal_bowl_ball) AS balls,
                   SUM(d.is_bowler_wicket) AS outs_wkts
            FROM fact_deliveries d
            JOIN dim_player p ON p.player_id = d.bowler_id
            WHERE d.is_super_over = 0
            GROUP BY p.player_name, d.match_phase
        """, conn).to_dict("records")

        # Match innings summary for drill-down (compact)
        match_bat = pd.read_sql_query("""
            SELECT f.match_id, f.innings_no, p.player_name, t.team_short AS team,
                   f.runs_scored AS r, f.balls_faced AS b, f.fours AS f4, f.sixes AS f6,
                   f.is_not_out AS no, f.dismissal_kind AS out_kind
            FROM fact_player_match_batting f
            JOIN dim_player p ON p.player_id = f.batter_id
            JOIN dim_team t ON t.team_id = f.batting_team_id
            ORDER BY f.match_id, f.innings_no, f.runs_scored DESC
        """, conn).to_dict("records")

        match_bowl = pd.read_sql_query("""
            SELECT f.match_id, f.innings_no, p.player_name, t.team_short AS team,
                   f.legal_balls AS lb, f.runs_conceded AS rc, f.wickets_taken AS w
            FROM fact_player_match_bowling f
            JOIN dim_player p ON p.player_id = f.bowler_id
            JOIN dim_team t ON t.team_id = f.bowling_team_id
            ORDER BY f.match_id, f.innings_no, f.wickets_taken DESC, f.runs_conceded ASC
        """, conn).to_dict("records")

        with open(ROOT / "reports" / "dq_metrics.json", "r", encoding="utf-8") as f:
            dq_metrics = json.load(f)

    payload = {
        "seasons": seasons,
        "teams": teams,
        "venues": venues,
        "matches": matches,
        "season_bat": season_bat,
        "season_bowl": season_bowl,
        "phase_stats": phase_stats,
        "match_bat": match_bat,
        "match_bowl": match_bowl,
        "dq_metrics": dq_metrics,
    }
    out_json = DASH_DIR / "dashboard_data.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(payload, f, separators=(",", ":"))
    print(f"Exported {out_json} ({out_json.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
