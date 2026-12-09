OPTIONS (SKIP=1, DIRECT=TRUE)
LOAD DATA
CHARACTERSET UTF8
INFILE '../../data/processed/dim_season.csv'
TRUNCATE INTO TABLE dim_season
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    season_id,
    season_year,
    era_label,
    total_matches,
    orange_cap_player,
    purple_cap_player
)
