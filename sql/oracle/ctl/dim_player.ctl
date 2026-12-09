OPTIONS (SKIP=1, DIRECT=TRUE)
LOAD DATA
CHARACTERSET UTF8
INFILE '../../data/processed/dim_player.csv'
TRUNCATE INTO TABLE dim_player
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    player_id,
    player_name,
    primary_role,
    first_season,
    last_season
)
