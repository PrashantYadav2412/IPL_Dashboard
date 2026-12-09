OPTIONS (SKIP=1, DIRECT=TRUE)
LOAD DATA
CHARACTERSET UTF8
INFILE '../../data/processed/dim_team.csv'
TRUNCATE INTO TABLE dim_team
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    team_id,
    team_canonical,
    team_short,
    is_active,
    legacy_names
)
