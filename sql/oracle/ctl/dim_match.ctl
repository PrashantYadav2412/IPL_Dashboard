OPTIONS (SKIP=1, DIRECT=TRUE)
LOAD DATA
CHARACTERSET UTF8
INFILE '../../data/processed/dim_match.csv'
TRUNCATE INTO TABLE dim_match
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    match_id,
    season_id,
    season_year,
    match_date DATE "YYYY-MM-DD",
    venue_id,
    team1_id,
    team2_id,
    toss_winner_id,
    toss_decision,
    result_type,
    winner_team_id,
    is_super_over_tie,
    player_of_match_id,
    match_label
)
