OPTIONS (SKIP=1, DIRECT=TRUE)
LOAD DATA
CHARACTERSET UTF8
INFILE '../../data/processed/fact_deliveries.csv'
TRUNCATE INTO TABLE fact_deliveries
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    delivery_id,
    match_id,
    season_id,
    innings_no,
    over_num,
    ball_num,
    match_phase,
    batter_id,
    bowler_id,
    non_striker_id,
    batting_team_id,
    bowling_team_id,
    extra_type,
    batsman_run,
    extras_run,
    total_run,
    bowler_conceded_run,
    is_legal_bat_ball,
    is_legal_bowl_ball,
    is_wide,
    is_noball,
    is_four,
    is_six,
    is_batter_dismissed,
    is_bowler_wicket,
    is_super_over,
    player_out_id,
    dismissal_kind
)
