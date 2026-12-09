OPTIONS (SKIP=1, DIRECT=TRUE)
LOAD DATA
CHARACTERSET UTF8
INFILE '../../data/processed/fact_player_match_batting.csv'
TRUNCATE INTO TABLE fact_player_match_batting
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    match_id,
    innings_no,
    batter_id,
    season_id,
    batting_team_id,
    opponent_team_id,
    runs_scored,
    balls_faced,
    fours,
    sixes,
    dot_balls_faced,
    raw_deliveries,
    is_dismissed,
    is_not_out,
    dismissal_kind
)
