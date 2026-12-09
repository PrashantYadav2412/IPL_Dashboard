OPTIONS (SKIP=1, DIRECT=TRUE)
LOAD DATA
CHARACTERSET UTF8
INFILE '../../data/processed/dim_venue.csv'
TRUNCATE INTO TABLE dim_venue
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    venue_id,
    venue_canonical,
    city_clean,
    country,
    raw_variants_count
)
