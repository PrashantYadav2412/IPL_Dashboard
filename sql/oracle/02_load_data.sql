-- ============================================================================
-- 02_load_data.sql
-- Oracle SQL*Loader & External Table / Directory Loading Script
-- Loads cleaned star-schema CSVs produced by scripts/clean_ipl_data.py
-- ============================================================================

-- ----------------------------------------------------------------------------
-- OPTION A: Oracle Directory + External Table Stage Load (Recommended in 19c+)
-- Replace '/opt/ipl_dashboard/data/processed' with your Oracle server path.
-- ----------------------------------------------------------------------------
/*
CREATE OR REPLACE DIRECTORY IPL_PROC_DIR AS '/opt/ipl_dashboard/data/processed';
GRANT READ, WRITE ON DIRECTORY IPL_PROC_DIR TO PUBLIC;
*/

-- External table example for dim_season.csv (pattern repeats for all tables)
/*
CREATE TABLE ext_dim_season (
    season_id          NUMBER(10),
    season_year        NUMBER(4),
    era_label          VARCHAR2(30),
    total_matches      NUMBER(5),
    orange_cap_player  VARCHAR2(120),
    purple_cap_player  VARCHAR2(120)
)
ORGANIZATION EXTERNAL (
    TYPE ORACLE_LOADER
    DEFAULT DIRECTORY IPL_PROC_DIR
    ACCESS PARAMETERS (
        RECORDS DELIMITED BY NEWLINE
        SKIP 1
        FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
        MISSING FIELD VALUES ARE NULL
    )
    LOCATION ('dim_season.csv')
)
REJECT LIMIT UNLIMITED;

INSERT /*+ APPEND */ INTO dim_season SELECT * FROM ext_dim_season;
COMMIT;
*/

-- ----------------------------------------------------------------------------
-- OPTION B: SQL*Loader (sqlldr) Batch Commands (Run from OS Shell)
-- Load order respects Foreign Key hierarchy: Dimensions -> dim_match -> Facts
-- ----------------------------------------------------------------------------
/*
sqlldr userid=ipl_user/password@//localhost:1521/ORCLPDB1 control=sql/oracle/ctl/dim_season.ctl log=dim_season.log
sqlldr userid=ipl_user/password@//localhost:1521/ORCLPDB1 control=sql/oracle/ctl/dim_team.ctl   log=dim_team.log
sqlldr userid=ipl_user/password@//localhost:1521/ORCLPDB1 control=sql/oracle/ctl/dim_venue.ctl  log=dim_venue.log
sqlldr userid=ipl_user/password@//localhost:1521/ORCLPDB1 control=sql/oracle/ctl/dim_player.ctl log=dim_player.log
sqlldr userid=ipl_user/password@//localhost:1521/ORCLPDB1 control=sql/oracle/ctl/dim_match.ctl  log=dim_match.log
sqlldr userid=ipl_user/password@//localhost:1521/ORCLPDB1 control=sql/oracle/ctl/fact_player_match_batting.ctl log=fact_bat.log
sqlldr userid=ipl_user/password@//localhost:1521/ORCLPDB1 control=sql/oracle/ctl/fact_player_match_bowling.ctl log=fact_bowl.log
sqlldr userid=ipl_user/password@//localhost:1521/ORCLPDB1 control=sql/oracle/ctl/fact_deliveries.ctl direct=true log=fact_deliv.log
*/

-- ----------------------------------------------------------------------------
-- OPTION C: Post-Load Data Integrity Verification Queries
-- ----------------------------------------------------------------------------
SELECT 'dim_season' AS table_name, COUNT(*) AS row_count FROM dim_season
UNION ALL SELECT 'dim_team', COUNT(*) FROM dim_team
UNION ALL SELECT 'dim_venue', COUNT(*) FROM dim_venue
UNION ALL SELECT 'dim_player', COUNT(*) FROM dim_player
UNION ALL SELECT 'dim_match', COUNT(*) FROM dim_match
UNION ALL SELECT 'fact_player_match_batting', COUNT(*) FROM fact_player_match_batting
UNION ALL SELECT 'fact_player_match_bowling', COUNT(*) FROM fact_player_match_bowling
UNION ALL SELECT 'fact_deliveries', COUNT(*) FROM fact_deliveries;

-- Gather Optimizer Statistics after bulk load
BEGIN
    DBMS_STATS.GATHER_SCHEMA_STATS(ownname => USER, cascade => TRUE);
END;
/
