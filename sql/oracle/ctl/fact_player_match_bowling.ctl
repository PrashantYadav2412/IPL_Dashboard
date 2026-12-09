OPTIONS (SKIP=1, DIRECT=TRUE)
LOAD DATA
CHARACTERSET UTF8
INFILE '../../data/processed/fact_player_match_bowling.csv'
TRUNCATE INTO TABLE fact_player_match_bowling
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    match_id,
    innings_no,
    bowler_id,
    season_id,
    bowling_team_id,
    opponent_team_id,
    legal_balls,
    runs_conceded,
    wickets_taken,
    dot_balls_bowled,
    wides_count,
    noballs_count,
    is_3w_haul,
    is_4w_haul,
    is_5w_haul
)
