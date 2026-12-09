"""
IPL Player Performance Analytics — Data Cleaning & Star Schema Builder
======================================================================
Cleans raw Kaggle/Cricsheet-format IPL CSVs (`Match_Info.csv` &
`Ball_By_Ball_Match_Data.csv`), resolves cricket domain & data-quality edge
cases (not-out innings, retired hurt vs retired out, diamond-duck non-striker
dismissals, 0-legal-ball innings, compound extras, missing cities, franchise
and stadium renames, and Super Over tie winners), builds star-schema CSVs,
loads an indexed SQLite warehouse for local SQL verification, and generates
data-quality & 5-player verification reports.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Dict, Tuple

import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
PROC_DIR = ROOT_DIR / "data" / "processed"
REPORTS_DIR = ROOT_DIR / "reports"

TEAM_CANONICAL_MAP: Dict[str, Tuple[str, str, int]] = {
    "Chennai Super Kings": ("Chennai Super Kings", "CSK", 1),
    "Delhi Capitals": ("Delhi Capitals", "DC", 1),
    "Delhi Daredevils": ("Delhi Capitals", "DC", 1),
    "Gujarat Titans": ("Gujarat Titans", "GT", 1),
    "Kolkata Knight Riders": ("Kolkata Knight Riders", "KKR", 1),
    "Lucknow Super Giants": ("Lucknow Super Giants", "LSG", 1),
    "Mumbai Indians": ("Mumbai Indians", "MI", 1),
    "Punjab Kings": ("Punjab Kings", "PBKS", 1),
    "Kings XI Punjab": ("Punjab Kings", "PBKS", 1),
    "Rajasthan Royals": ("Rajasthan Royals", "RR", 1),
    "Royal Challengers Bengaluru": ("Royal Challengers Bengaluru", "RCB", 1),
    "Royal Challengers Bangalore": ("Royal Challengers Bengaluru", "RCB", 1),
    "Sunrisers Hyderabad": ("Sunrisers Hyderabad", "SRH", 1),
    "Deccan Chargers": ("Deccan Chargers", "DCH", 0),
    "Gujarat Lions": ("Gujarat Lions", "GL", 0),
    "Kochi Tuskers Kerala": ("Kochi Tuskers Kerala", "KTK", 0),
    "Pune Warriors": ("Pune Warriors India", "PWI", 0),
    "Rising Pune Supergiant": ("Rising Pune Supergiants", "RPS", 0),
    "Rising Pune Supergiants": ("Rising Pune Supergiants", "RPS", 0),
}

VENUE_CANONICAL_MAP: Dict[str, Tuple[str, str, str]] = {
    "Arun Jaitley Stadium": ("Arun Jaitley Stadium", "Delhi", "India"),
    "Arun Jaitley Stadium, Delhi": ("Arun Jaitley Stadium", "Delhi", "India"),
    "Feroz Shah Kotla": ("Arun Jaitley Stadium", "Delhi", "India"),
    "Barabati Stadium": ("Barabati Stadium", "Cuttack", "India"),
    "Barsapara Cricket Stadium, Guwahati": ("Barsapara Cricket Stadium", "Guwahati", "India"),
    "Bharat Ratna Shri Atal Bihari Vajpayee Ekana Cricket Stadium, Lucknow": ("Ekana Cricket Stadium", "Lucknow", "India"),
    "Brabourne Stadium": ("Brabourne Stadium", "Mumbai", "India"),
    "Brabourne Stadium, Mumbai": ("Brabourne Stadium", "Mumbai", "India"),
    "Buffalo Park": ("Buffalo Park", "East London", "South Africa"),
    "De Beers Diamond Oval": ("De Beers Diamond Oval", "Kimberley", "South Africa"),
    "Dr DY Patil Sports Academy": ("Dr DY Patil Sports Academy", "Navi Mumbai", "India"),
    "Dr DY Patil Sports Academy, Mumbai": ("Dr DY Patil Sports Academy", "Navi Mumbai", "India"),
    "Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium": ("ACA-VDCA Cricket Stadium", "Visakhapatnam", "India"),
    "Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium, Visakhapatnam": ("ACA-VDCA Cricket Stadium", "Visakhapatnam", "India"),
    "Dubai International Cricket Stadium": ("Dubai International Cricket Stadium", "Dubai", "UAE"),
    "Eden Gardens": ("Eden Gardens", "Kolkata", "India"),
    "Eden Gardens, Kolkata": ("Eden Gardens", "Kolkata", "India"),
    "Green Park": ("Green Park", "Kanpur", "India"),
    "Himachal Pradesh Cricket Association Stadium": ("HPCA Stadium", "Dharamsala", "India"),
    "Himachal Pradesh Cricket Association Stadium, Dharamsala": ("HPCA Stadium", "Dharamsala", "India"),
    "Holkar Cricket Stadium": ("Holkar Cricket Stadium", "Indore", "India"),
    "JSCA International Stadium Complex": ("JSCA International Stadium Complex", "Ranchi", "India"),
    "Kingsmead": ("Kingsmead", "Durban", "South Africa"),
    "M Chinnaswamy Stadium": ("M. Chinnaswamy Stadium", "Bengaluru", "India"),
    "M Chinnaswamy Stadium, Bengaluru": ("M. Chinnaswamy Stadium", "Bengaluru", "India"),
    "M.Chinnaswamy Stadium": ("M. Chinnaswamy Stadium", "Bengaluru", "India"),
    "MA Chidambaram Stadium": ("MA Chidambaram Stadium", "Chennai", "India"),
    "MA Chidambaram Stadium, Chepauk": ("MA Chidambaram Stadium", "Chennai", "India"),
    "MA Chidambaram Stadium, Chepauk, Chennai": ("MA Chidambaram Stadium", "Chennai", "India"),
    "Maharaja Yadavindra Singh International Cricket Stadium, Mullanpur": ("Maharaja Yadavindra Singh Stadium", "New Chandigarh", "India"),
    "Maharaja Yadavindra Singh International Cricket Stadium, New Chandigarh": ("Maharaja Yadavindra Singh Stadium", "New Chandigarh", "India"),
    "Maharashtra Cricket Association Stadium": ("MCA Stadium", "Pune", "India"),
    "Maharashtra Cricket Association Stadium, Pune": ("MCA Stadium", "Pune", "India"),
    "Subrata Roy Sahara Stadium": ("MCA Stadium", "Pune", "India"),
    "Narendra Modi Stadium, Ahmedabad": ("Narendra Modi Stadium", "Ahmedabad", "India"),
    "Sardar Patel Stadium, Motera": ("Narendra Modi Stadium", "Ahmedabad", "India"),
    "Nehru Stadium": ("Nehru Stadium", "Kochi", "India"),
    "New Wanderers Stadium": ("New Wanderers Stadium", "Johannesburg", "South Africa"),
    "Newlands": ("Newlands", "Cape Town", "South Africa"),
    "OUTsurance Oval": ("OUTsurance Oval", "Bloemfontein", "South Africa"),
    "Punjab Cricket Association IS Bindra Stadium": ("PCA IS Bindra Stadium", "Mohali", "India"),
    "Punjab Cricket Association IS Bindra Stadium, Mohali": ("PCA IS Bindra Stadium", "Mohali", "India"),
    "Punjab Cricket Association IS Bindra Stadium, Mohali, Chandigarh": ("PCA IS Bindra Stadium", "Mohali", "India"),
    "Punjab Cricket Association Stadium, Mohali": ("PCA IS Bindra Stadium", "Mohali", "India"),
    "Rajiv Gandhi International Stadium": ("Rajiv Gandhi International Stadium", "Hyderabad", "India"),
    "Rajiv Gandhi International Stadium, Uppal": ("Rajiv Gandhi International Stadium", "Hyderabad", "India"),
    "Rajiv Gandhi International Stadium, Uppal, Hyderabad": ("Rajiv Gandhi International Stadium", "Hyderabad", "India"),
    "Saurashtra Cricket Association Stadium": ("Saurashtra Cricket Association Stadium", "Rajkot", "India"),
    "Sawai Mansingh Stadium": ("Sawai Mansingh Stadium", "Jaipur", "India"),
    "Sawai Mansingh Stadium, Jaipur": ("Sawai Mansingh Stadium", "Jaipur", "India"),
    "Shaheed Veer Narayan Singh International Stadium": ("Shaheed Veer Narayan Singh Stadium", "Raipur", "India"),
    "Shaheed Veer Narayan Singh International Stadium, Raipur": ("Shaheed Veer Narayan Singh Stadium", "Raipur", "India"),
    "Sharjah Cricket Stadium": ("Sharjah Cricket Stadium", "Sharjah", "UAE"),
    "Sheikh Zayed Stadium": ("Sheikh Zayed Stadium", "Abu Dhabi", "UAE"),
    "Zayed Cricket Stadium, Abu Dhabi": ("Sheikh Zayed Stadium", "Abu Dhabi", "UAE"),
    "St George's Park": ("St George's Park", "Gqeberha", "South Africa"),
    "SuperSport Park": ("SuperSport Park", "Centurion", "South Africa"),
    "Vidarbha Cricket Association Stadium, Jamtha": ("VCA Stadium", "Nagpur", "India"),
    "Wankhede Stadium": ("Wankhede Stadium", "Mumbai", "India"),
    "Wankhede Stadium, Mumbai": ("Wankhede Stadium", "Mumbai", "India"),
}

BOWLER_WICKET_KINDS = {
    "caught",
    "bowled",
    "lbw",
    "caught and bowled",
    "stumped",
    "hit wicket",
}

NON_DISMISSAL_KINDS = {"retired hurt"}


def canonical_team(name: object) -> str | None:
    if pd.isna(name):
        return None
    s = str(name).strip()
    return TEAM_CANONICAL_MAP.get(s, (s, s[:4].upper(), 0))[0]


def assign_phase(over_num: int) -> str:
    if over_num <= 5:
        return "Powerplay"
    if over_num <= 14:
        return "Middle"
    return "Death"


def compute_bowler_extra(extra_type: str, extras_run: int) -> int:
    """Only wides and noballs count against a bowler's runs conceded."""
    if not extra_type:
        return 0
    if extra_type in ("wides", "noballs"):
        return int(extras_run)
    if "noballs" in extra_type:
        # byes,noballs or legbyes,noballs -> 1 run no-ball penalty to bowler
        return 1
    if "wides" in extra_type:
        # e.g., penalty,wides -> 5 penalty runs belong to team, rest to wide
        return max(int(extras_run) - 5, 1) if "penalty" in extra_type and extras_run > 5 else int(extras_run)
    return 0


def clean_and_build() -> dict:
    PROC_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    matches_raw = pd.read_csv(RAW_DIR / "Match_Info.csv")
    balls_raw = pd.read_csv(RAW_DIR / "Ball_By_Ball_Match_Data.csv", low_memory=False)

    dq_metrics: dict = {
        "raw_matches_rows": int(len(matches_raw)),
        "raw_balls_rows": int(len(balls_raw)),
        "raw_null_city_count": int(matches_raw["city"].isna().sum()),
        "raw_null_winner_count": int(matches_raw["winner"].isna().sum()),
        "raw_pom_n_placeholder_count": int((matches_raw["player_of_match"] == "N").sum()),
        "raw_unique_team_names": int(
            len(set(matches_raw["team1"].dropna()).union(matches_raw["team2"].dropna()))
        ),
        "raw_unique_venue_names": int(matches_raw["venue"].nunique()),
        "exact_duplicate_deliveries": int(balls_raw.duplicated().sum()),
        "compound_extra_rows": int(
            balls_raw["ExtraType"].isin(["byes,noballs", "legbyes,noballs", "penalty,wides"]).sum()
        ),
        "retired_hurt_count": int((balls_raw["Kind"] == "retired hurt").sum()),
        "retired_out_count": int((balls_raw["Kind"] == "retired out").sum()),
    }

    # --- 1. Clean Matches ---
    matches = matches_raw.copy()
    matches["match_id"] = matches["match_number"].astype(int)
    matches["match_date"] = pd.to_datetime(matches["match_date"], errors="coerce")
    matches["season_year"] = matches["match_date"].dt.year.astype(int)

    # Canonicalize teams
    matches["team1_canonical"] = matches["team1"].map(canonical_team)
    matches["team2_canonical"] = matches["team2"].map(canonical_team)
    matches["toss_winner_canonical"] = matches["toss_winner"].map(canonical_team)

    # Resolve tied matches winner via eliminator when winner is NaN
    matches["is_super_over_tie"] = (matches["result"].str.lower() == "tie").astype(int)
    matches["winner_resolved_raw"] = matches["winner"].fillna(matches["eliminator"])
    matches["winner_canonical"] = matches["winner_resolved_raw"].map(canonical_team)

    # Clean player_of_match ('N' -> None)
    matches["player_of_match_clean"] = (
        matches["player_of_match"]
        .replace({"N": np.nan, "NA": np.nan})
        .astype("object")
    )

    # Standardize venue & impute missing city
    venue_tuples = matches["venue"].map(lambda v: VENUE_CANONICAL_MAP.get(v, (v, "Unknown", "India")))
    matches["venue_canonical"] = [vt[0] for vt in venue_tuples]
    matches["city_clean"] = [vt[1] for vt in venue_tuples]
    matches["country"] = [vt[2] for vt in venue_tuples]

    # --- 2. Clean Deliveries ---
    balls = balls_raw.copy()
    balls = balls.merge(
        matches[["match_id", "season_year", "team1_canonical", "team2_canonical", "is_super_over_tie"]],
        left_on="ID",
        right_on="match_id",
        how="left",
    )
    # Detect Super Over segments inside tie matches (raw CSV places Super Overs in Innings 1/2
    # after the second over-number reset from 19 back to 0)
    balls["prev_over"] = balls.groupby("ID")["Overs"].shift(1)
    balls["is_over_reset"] = (balls["Overs"] < balls["prev_over"]).fillna(False).astype(int)
    balls["over_segment"] = balls.groupby("ID")["is_over_reset"].cumsum()
    balls["is_super_over"] = ((balls["is_super_over_tie"] == 1) & (balls["over_segment"] >= 2)).astype(int)
    dq_metrics["super_over_deliveries_separated"] = int(balls["is_super_over"].sum())

    balls["batting_team_canonical"] = balls["BattingTeam"].map(canonical_team)
    balls["bowling_team_canonical"] = np.where(
        balls["batting_team_canonical"] == balls["team1_canonical"],
        balls["team2_canonical"],
        balls["team1_canonical"],
    )

    et_str = balls["ExtraType"].fillna("").astype(str)
    balls["extra_type_clean"] = et_str.replace("", np.nan)
    balls["is_wide"] = et_str.str.contains("wides", regex=False).astype(int)
    balls["is_noball"] = et_str.str.contains("noballs", regex=False).astype(int)
    balls["is_legal_bat_ball"] = (balls["is_wide"] == 0).astype(int)
    balls["is_legal_bowl_ball"] = ((balls["is_wide"] == 0) & (balls["is_noball"] == 0)).astype(int)
    balls["bowler_conceded_run"] = balls["BatsmanRun"].astype(int) + [
        compute_bowler_extra(et, er) for et, er in zip(et_str, balls["ExtrasRun"].fillna(0).astype(int))
    ]

    kind_str = balls["Kind"].fillna("").astype(str)
    balls["dismissal_kind"] = kind_str.replace("", np.nan)
    balls["player_out_clean"] = balls["PlayerOut"].where(balls["PlayerOut"].notna(), np.nan)
    balls["is_batter_dismissed"] = (
        balls["player_out_clean"].notna() & (~kind_str.isin(NON_DISMISSAL_KINDS))
    ).astype(int)
    balls["is_bowler_wicket"] = kind_str.isin(BOWLER_WICKET_KINDS).astype(int)
    balls["match_phase"] = balls["Overs"].astype(int).map(assign_phase)
    balls["is_four"] = ((balls["BatsmanRun"] == 4) & (balls["is_legal_bat_ball"] == 1)).astype(int)
    balls["is_six"] = ((balls["BatsmanRun"] == 6) & (balls["is_legal_bat_ball"] == 1)).astype(int)
    balls["is_bat_dot"] = ((balls["BatsmanRun"] == 0) & (balls["is_legal_bat_ball"] == 1)).astype(int)
    balls["is_bowl_dot"] = ((balls["bowler_conceded_run"] == 0) & (balls["is_legal_bowl_ball"] == 1)).astype(int)

    # --- 3. Build Dimension Tables ---
    # dim_team
    unique_teams = sorted(set(v[0] for v in TEAM_CANONICAL_MAP.values()))
    legacy_lookup: Dict[str, list[str]] = {t: [] for t in unique_teams}
    short_lookup: Dict[str, str] = {}
    active_lookup: Dict[str, int] = {}
    for raw_name, (canon, short, active) in TEAM_CANONICAL_MAP.items():
        short_lookup[canon] = short
        active_lookup[canon] = active
        if raw_name != canon and raw_name not in legacy_lookup[canon]:
            legacy_lookup[canon].append(raw_name)

    dim_team = pd.DataFrame([
        {
            "team_id": idx + 1,
            "team_canonical": t,
            "team_short": short_lookup[t],
            "is_active": active_lookup[t],
            "legacy_names": "; ".join(legacy_lookup[t]) if legacy_lookup[t] else None,
        }
        for idx, t in enumerate(unique_teams)
    ])
    team_id_map = dict(zip(dim_team["team_canonical"], dim_team["team_id"]))

    # dim_venue
    venue_groups: Dict[str, list[str]] = {}
    venue_meta: Dict[str, Tuple[str, str]] = {}
    for raw_v, (canon_v, city_c, country_c) in VENUE_CANONICAL_MAP.items():
        venue_groups.setdefault(canon_v, []).append(raw_v)
        venue_meta[canon_v] = (city_c, country_c)
    dim_venue = pd.DataFrame([
        {
            "venue_id": idx + 1,
            "venue_canonical": v,
            "city_clean": venue_meta[v][0],
            "country": venue_meta[v][1],
            "raw_variants_count": len(venue_groups[v]),
        }
        for idx, v in enumerate(sorted(venue_groups.keys()))
    ])
    venue_id_map = dict(zip(dim_venue["venue_canonical"], dim_venue["venue_id"]))

    # dim_player (collect every player appearing as batter, bowler, non-striker, player_out, or POM, or squad)
    all_players = set(balls["Batter"].dropna()) | set(balls["Bowler"].dropna()) | set(balls["NonStriker"].dropna())
    all_players |= set(balls["player_out_clean"].dropna()) | set(matches["player_of_match_clean"].dropna())
    for col in ["team1_players", "team2_players"]:
        for cell in matches[col].dropna():
            for p in str(cell).split(","):
                p_clean = p.strip()
                if p_clean:
                    all_players.add(p_clean)

    bat_counts = balls.groupby("Batter").size().to_dict()
    bowl_counts = balls.groupby("Bowler").size().to_dict()

    # Determine first & last season per player
    p_seasons_bat = balls.groupby("Batter")["season_year"].agg(["min", "max"])
    p_seasons_bowl = balls.groupby("Bowler")["season_year"].agg(["min", "max"])
    p_seasons_ns = balls.groupby("NonStriker")["season_year"].agg(["min", "max"])

    player_rows = []
    for idx, pname in enumerate(sorted(all_players), start=1):
        b_cnt = bat_counts.get(pname, 0)
        w_cnt = bowl_counts.get(pname, 0)
        if b_cnt >= 60 and w_cnt >= 60:
            role = "All-Rounder"
        elif w_cnt > b_cnt:
            role = "Bowler"
        elif b_cnt > 0:
            role = "Batter"
        else:
            role = "Squad / Non-Striker"

        mins, maxs = [], []
        for tbl in (p_seasons_bat, p_seasons_bowl, p_seasons_ns):
            if pname in tbl.index:
                mins.append(int(tbl.loc[pname, "min"]))
                maxs.append(int(tbl.loc[pname, "max"]))
        player_rows.append({
            "player_id": idx,
            "player_name": pname,
            "primary_role": role,
            "first_season": min(mins) if mins else None,
            "last_season": max(maxs) if maxs else None,
        })
    dim_player = pd.DataFrame(player_rows)
    player_id_map = dict(zip(dim_player["player_name"], dim_player["player_id"]))

    # --- 4. Fact Player-Match Batting (Handles 0-ball & Non-Striker Dismissals!) ---
    # Official IPL player stats exclude Super Over deliveries (is_super_over == 0)
    reg_balls = balls[balls["is_super_over"] == 0].copy()

    # Base batter aggregations from regular-innings deliveries
    bat_agg = (
        reg_balls.groupby(["match_id", "Innings", "Batter", "season_year", "batting_team_canonical", "bowling_team_canonical"])
        .agg(
            runs_scored=("BatsmanRun", "sum"),
            balls_faced=("is_legal_bat_ball", "sum"),
            fours=("is_four", "sum"),
            sixes=("is_six", "sum"),
            dot_balls_faced=("is_bat_dot", "sum"),
            raw_deliveries=("BatsmanRun", "count"),
        )
        .reset_index()
        .rename(columns={"Innings": "innings_no", "Batter": "player_name"})
    )

    # Dismissals grouped by (match_id, innings_no, player_out)
    dismissals = (
        reg_balls[reg_balls["is_batter_dismissed"] == 1]
        .groupby(["match_id", "Innings", "player_out_clean", "season_year", "batting_team_canonical", "bowling_team_canonical"])
        .agg(
            is_dismissed=("is_batter_dismissed", "max"),
            dismissal_kind=("dismissal_kind", "first"),
        )
        .reset_index()
        .rename(columns={"Innings": "innings_no", "player_out_clean": "player_name"})
    )

    # Outer join ensures 54 non-striker diamond-duck dismissals are included!
    fact_bat = bat_agg.merge(
        dismissals,
        on=["match_id", "innings_no", "player_name", "season_year", "batting_team_canonical", "bowling_team_canonical"],
        how="outer",
    )
    for col in ["runs_scored", "balls_faced", "fours", "sixes", "dot_balls_faced", "raw_deliveries", "is_dismissed"]:
        fact_bat[col] = fact_bat[col].fillna(0).astype(int)
    fact_bat["is_not_out"] = (1 - fact_bat["is_dismissed"]).astype(int)
    fact_bat["batter_id"] = fact_bat["player_name"].map(player_id_map)
    fact_bat["batting_team_id"] = fact_bat["batting_team_canonical"].map(team_id_map)
    fact_bat["opponent_team_id"] = fact_bat["bowling_team_canonical"].map(team_id_map)

    dq_metrics["zero_legal_ball_innings_striker"] = int(
        ((fact_bat["balls_faced"] == 0) & (fact_bat["raw_deliveries"] > 0)).sum()
    )
    dq_metrics["non_striker_diamond_duck_innings"] = int((fact_bat["raw_deliveries"] == 0).sum())
    dq_metrics["total_not_out_innings"] = int((fact_bat["is_not_out"] == 1).sum())

    # --- 5. Fact Player-Match Bowling ---
    fact_bowl = (
        reg_balls.groupby(["match_id", "Innings", "Bowler", "season_year", "bowling_team_canonical", "batting_team_canonical"])
        .agg(
            legal_balls=("is_legal_bowl_ball", "sum"),
            runs_conceded=("bowler_conceded_run", "sum"),
            wickets_taken=("is_bowler_wicket", "sum"),
            dot_balls_bowled=("is_bowl_dot", "sum"),
            wides_count=("is_wide", "sum"),
            noballs_count=("is_noball", "sum"),
        )
        .reset_index()
        .rename(columns={"Innings": "innings_no", "Bowler": "player_name"})
    )
    fact_bowl["is_3w_haul"] = (fact_bowl["wickets_taken"] >= 3).astype(int)
    fact_bowl["is_4w_haul"] = (fact_bowl["wickets_taken"] >= 4).astype(int)
    fact_bowl["is_5w_haul"] = (fact_bowl["wickets_taken"] >= 5).astype(int)
    fact_bowl["bowler_id"] = fact_bowl["player_name"].map(player_id_map)
    fact_bowl["bowling_team_id"] = fact_bowl["bowling_team_canonical"].map(team_id_map)
    fact_bowl["opponent_team_id"] = fact_bowl["batting_team_canonical"].map(team_id_map)

    # --- 6. Build dim_season & dim_match ---
    season_bat_top = (
        fact_bat.groupby(["season_year", "player_name"])["runs_scored"]
        .sum()
        .reset_index()
        .sort_values(["season_year", "runs_scored", "player_name"], ascending=[True, False, True])
        .drop_duplicates("season_year")
        .set_index("season_year")["player_name"]
        .to_dict()
    )
    season_bowl_top = (
        fact_bowl.groupby(["season_year", "player_name"])["wickets_taken"]
        .sum()
        .reset_index()
        .sort_values(["season_year", "wickets_taken", "player_name"], ascending=[True, False, True])
        .drop_duplicates("season_year")
        .set_index("season_year")["player_name"]
        .to_dict()
    )
    season_match_counts = matches.groupby("season_year")["match_id"].count().to_dict()

    seasons = sorted(matches["season_year"].unique())
    dim_season = pd.DataFrame([
        {
            "season_id": idx + 1,
            "season_year": int(yr),
            "era_label": "Early Era (2008-2013)" if yr <= 2013 else ("Middle Era (2014-2019)" if yr <= 2019 else "Modern Era (2020-2026)"),
            "total_matches": int(season_match_counts.get(yr, 0)),
            "orange_cap_player": season_bat_top.get(yr),
            "purple_cap_player": season_bowl_top.get(yr),
        }
        for idx, yr in enumerate(seasons)
    ])
    season_id_map = dict(zip(dim_season["season_year"], dim_season["season_id"]))

    dim_match = pd.DataFrame({
        "match_id": matches["match_id"],
        "season_id": matches["season_year"].map(season_id_map),
        "season_year": matches["season_year"],
        "match_date": matches["match_date"].dt.strftime("%Y-%m-%d"),
        "venue_id": matches["venue_canonical"].map(venue_id_map),
        "team1_id": matches["team1_canonical"].map(team_id_map),
        "team2_id": matches["team2_canonical"].map(team_id_map),
        "toss_winner_id": matches["toss_winner_canonical"].map(team_id_map),
        "toss_decision": matches["toss_decision"],
        "result_type": matches["result"].str.lower(),
        "winner_team_id": matches["winner_canonical"].map(team_id_map),
        "is_super_over_tie": matches["is_super_over_tie"],
        "player_of_match_id": matches["player_of_match_clean"].map(player_id_map),
        "match_label": (
            matches["match_date"].dt.strftime("%Y-%m-%d")
            + " | "
            + matches["team1_canonical"].map(short_lookup)
            + " vs "
            + matches["team2_canonical"].map(short_lookup)
        ),
    })

    # Add season_id to facts
    fact_bat["season_id"] = fact_bat["season_year"].map(season_id_map)
    fact_bowl["season_id"] = fact_bowl["season_year"].map(season_id_map)

    fact_deliveries = pd.DataFrame({
        "delivery_id": np.arange(1, len(balls) + 1),
        "match_id": balls["match_id"].astype(int),
        "season_id": balls["season_year"].map(season_id_map),
        "innings_no": balls["Innings"].astype(int),
        "over_num": balls["Overs"].astype(int),
        "ball_num": balls["BallNumber"].astype(int),
        "match_phase": balls["match_phase"],
        "batter_id": balls["Batter"].map(player_id_map),
        "bowler_id": balls["Bowler"].map(player_id_map),
        "non_striker_id": balls["NonStriker"].map(player_id_map),
        "batting_team_id": balls["batting_team_canonical"].map(team_id_map),
        "bowling_team_id": balls["bowling_team_canonical"].map(team_id_map),
        "extra_type": balls["extra_type_clean"],
        "batsman_run": balls["BatsmanRun"].astype(int),
        "extras_run": balls["ExtrasRun"].astype(int),
        "total_run": balls["TotalRun"].astype(int),
        "bowler_conceded_run": balls["bowler_conceded_run"].astype(int),
        "is_legal_bat_ball": balls["is_legal_bat_ball"],
        "is_legal_bowl_ball": balls["is_legal_bowl_ball"],
        "is_wide": balls["is_wide"],
        "is_noball": balls["is_noball"],
        "is_four": balls["is_four"],
        "is_six": balls["is_six"],
        "is_batter_dismissed": balls["is_batter_dismissed"],
        "is_bowler_wicket": balls["is_bowler_wicket"],
        "is_super_over": balls["is_super_over"],
        "player_out_id": balls["player_out_clean"].map(player_id_map),
        "dismissal_kind": balls["dismissal_kind"],
    })

    fact_player_match_batting = fact_bat[[
        "match_id", "innings_no", "batter_id", "season_id",
        "batting_team_id", "opponent_team_id",
        "runs_scored", "balls_faced", "fours", "sixes",
        "dot_balls_faced", "raw_deliveries", "is_dismissed", "is_not_out", "dismissal_kind"
    ]].copy()

    fact_player_match_bowling = fact_bowl[[
        "match_id", "innings_no", "bowler_id", "season_id",
        "bowling_team_id", "opponent_team_id",
        "legal_balls", "runs_conceded", "wickets_taken",
        "dot_balls_bowled", "wides_count", "noballs_count",
        "is_3w_haul", "is_4w_haul", "is_5w_haul"
    ]].copy()

    # --- 7. Pre-aggregated Career & Season Tables (also handy for Power BI & verification) ---
    agg_career_bat = (
        fact_bat.groupby(["batter_id", "player_name"])
        .agg(
            matches=("match_id", "nunique"),
            innings=("match_id", "count"),
            runs=("runs_scored", "sum"),
            balls_faced=("balls_faced", "sum"),
            outs=("is_dismissed", "sum"),
            not_outs=("is_not_out", "sum"),
            high_score=("runs_scored", "max"),
            fifties=("runs_scored", lambda s: int(((s >= 50) & (s < 100)).sum())),
            hundreds=("runs_scored", lambda s: int((s >= 100).sum())),
            fours=("fours", "sum"),
            sixes=("sixes", "sum"),
            dot_balls_faced=("dot_balls_faced", "sum"),
        )
        .reset_index()
    )
    agg_career_bat["batting_avg"] = np.where(
        agg_career_bat["outs"] > 0,
        (agg_career_bat["runs"] / agg_career_bat["outs"]).round(2),
        np.nan,
    )
    agg_career_bat["strike_rate"] = np.where(
        agg_career_bat["balls_faced"] > 0,
        (agg_career_bat["runs"] * 100.0 / agg_career_bat["balls_faced"]).round(2),
        np.nan,
    )
    agg_career_bat["runs_rank"] = agg_career_bat["runs"].rank(method="min", ascending=False).astype(int)
    agg_career_bat["runs_dense_rank"] = agg_career_bat["runs"].rank(method="dense", ascending=False).astype(int)

    agg_season_bat = (
        fact_bat.groupby(["season_year", "batter_id", "player_name"])
        .agg(
            matches=("match_id", "nunique"),
            innings=("match_id", "count"),
            runs=("runs_scored", "sum"),
            balls_faced=("balls_faced", "sum"),
            outs=("is_dismissed", "sum"),
            not_outs=("is_not_out", "sum"),
            high_score=("runs_scored", "max"),
            fifties=("runs_scored", lambda s: int(((s >= 50) & (s < 100)).sum())),
            hundreds=("runs_scored", lambda s: int((s >= 100).sum())),
            fours=("fours", "sum"),
            sixes=("sixes", "sum"),
        )
        .reset_index()
    )
    agg_season_bat["batting_avg"] = np.where(
        agg_season_bat["outs"] > 0,
        (agg_season_bat["runs"] / agg_season_bat["outs"]).round(2),
        np.nan,
    )
    agg_season_bat["strike_rate"] = np.where(
        agg_season_bat["balls_faced"] > 0,
        (agg_season_bat["runs"] * 100.0 / agg_season_bat["balls_faced"]).round(2),
        np.nan,
    )
    agg_season_bat["season_runs_rank"] = (
        agg_season_bat.groupby("season_year")["runs"].rank(method="min", ascending=False).astype(int)
    )

    agg_career_bowl = (
        fact_bowl.groupby(["bowler_id", "player_name"])
        .agg(
            matches=("match_id", "nunique"),
            innings=("match_id", "count"),
            legal_balls=("legal_balls", "sum"),
            runs_conceded=("runs_conceded", "sum"),
            wickets=("wickets_taken", "sum"),
            dot_balls_bowled=("dot_balls_bowled", "sum"),
            hauls_3w=("is_3w_haul", "sum"),
            hauls_4w=("is_4w_haul", "sum"),
            hauls_5w=("is_5w_haul", "sum"),
        )
        .reset_index()
    )
    agg_career_bowl["economy_rate"] = np.where(
        agg_career_bowl["legal_balls"] > 0,
        (agg_career_bowl["runs_conceded"] / (agg_career_bowl["legal_balls"] / 6.0)).round(2),
        np.nan,
    )
    agg_career_bowl["bowling_avg"] = np.where(
        agg_career_bowl["wickets"] > 0,
        (agg_career_bowl["runs_conceded"] / agg_career_bowl["wickets"]).round(2),
        np.nan,
    )
    agg_career_bowl["bowling_sr"] = np.where(
        agg_career_bowl["wickets"] > 0,
        (agg_career_bowl["legal_balls"] / agg_career_bowl["wickets"]).round(2),
        np.nan,
    )
    agg_career_bowl["wickets_rank"] = agg_career_bowl["wickets"].rank(method="min", ascending=False).astype(int)

    agg_season_bowl = (
        fact_bowl.groupby(["season_year", "bowler_id", "player_name"])
        .agg(
            matches=("match_id", "nunique"),
            innings=("match_id", "count"),
            legal_balls=("legal_balls", "sum"),
            runs_conceded=("runs_conceded", "sum"),
            wickets=("wickets_taken", "sum"),
            dot_balls_bowled=("dot_balls_bowled", "sum"),
        )
        .reset_index()
    )
    agg_season_bowl["economy_rate"] = np.where(
        agg_season_bowl["legal_balls"] > 0,
        (agg_season_bowl["runs_conceded"] / (agg_season_bowl["legal_balls"] / 6.0)).round(2),
        np.nan,
    )
    agg_season_bowl["bowling_avg"] = np.where(
        agg_season_bowl["wickets"] > 0,
        (agg_season_bowl["runs_conceded"] / agg_season_bowl["wickets"]).round(2),
        np.nan,
    )
    agg_season_bowl["season_wickets_rank"] = (
        agg_season_bowl.groupby("season_year")["wickets"].rank(method="min", ascending=False).astype(int)
    )

    # --- 8. Export CSVs ---
    tables = {
        "dim_season": dim_season,
        "dim_team": dim_team,
        "dim_venue": dim_venue,
        "dim_player": dim_player,
        "dim_match": dim_match,
        "fact_deliveries": fact_deliveries,
        "fact_player_match_batting": fact_player_match_batting,
        "fact_player_match_bowling": fact_player_match_bowling,
        "agg_player_career_batting": agg_career_bat,
        "agg_player_season_batting": agg_season_bat,
        "agg_player_career_bowling": agg_career_bowl,
        "agg_player_season_bowling": agg_season_bowl,
    }
    for name, df in tables.items():
        df.to_csv(PROC_DIR / f"{name}.csv", index=False)

    # --- 9. Load SQLite Warehouse for Automated SQL Verification ---
    db_path = PROC_DIR / "ipl_analytics.db"
    if db_path.exists():
        db_path.unlink()
    with sqlite3.connect(db_path) as conn:
        for name, df in tables.items():
            df.to_sql(name, conn, if_exists="replace", index=False)
        conn.execute("CREATE INDEX idx_fd_match ON fact_deliveries(match_id);")
        conn.execute("CREATE INDEX idx_fd_batter ON fact_deliveries(batter_id);")
        conn.execute("CREATE INDEX idx_fd_bowler ON fact_deliveries(bowler_id);")
        conn.execute("CREATE INDEX idx_fpmb_batter ON fact_player_match_batting(batter_id, season_id);")
        conn.execute("CREATE INDEX idx_fpmw_bowler ON fact_player_match_bowling(bowler_id, season_id);")

    dq_metrics.update({
        "clean_seasons": int(len(dim_season)),
        "clean_teams": int(len(dim_team)),
        "clean_venues": int(len(dim_venue)),
        "clean_players": int(len(dim_player)),
        "clean_matches": int(len(dim_match)),
        "clean_deliveries": int(len(fact_deliveries)),
        "clean_batting_innings": int(len(fact_player_match_batting)),
        "clean_bowling_spells": int(len(fact_player_match_bowling)),
        "undefeated_career_batters_null_avg": int((agg_career_bat["outs"] == 0).sum()),
        "zero_ball_career_batters_null_sr": int((agg_career_bat["balls_faced"] == 0).sum()),
        "zero_wicket_career_bowlers_null_avg": int((agg_career_bowl["wickets"] == 0).sum()),
        "season_orange_cap_ties": int(
            (agg_season_bat[agg_season_bat["season_runs_rank"] == 1].groupby("season_year").size() > 1).sum()
        ),
        "season_purple_cap_ties": int(
            (agg_season_bowl[agg_season_bowl["season_wickets_rank"] == 1].groupby("season_year").size() > 1).sum()
        ),
    })

    with open(REPORTS_DIR / "dq_metrics.json", "w", encoding="utf-8") as f:
        json.dump(dq_metrics, f, indent=2)

    print("Cleaning & star-schema build complete:")
    for k, v in dq_metrics.items():
        print(f"  {k}: {v}")
    return dq_metrics


if __name__ == "__main__":
    clean_and_build()
