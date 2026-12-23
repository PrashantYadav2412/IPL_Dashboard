# Star Schema & ER Diagram — IPL Performance Warehouse

## 1. Architecture Overview

The warehouse follows a **Kimball Star Schema** designed for Oracle SQL and Power BI Direct/Import star-schema modeling:

- **5 Conformed Dimension Tables**:
  - `dim_season`: Season calendar (`2008`–`2026`), match count, Orange Cap & Purple Cap metadata.
  - `dim_team`: Canonical franchise master (`team_id`, `team_canonical`, `team_short`, `is_active`, `legacy_names`).
  - `dim_venue`: Standardized stadium and city mapping (`venue_id`, `venue_canonical`, `city_clean`, `country`).
  - `dim_player`: Unique player directory (`player_id`, `player_name`, `primary_role`, `first_season`, `last_season`).
  - `dim_match`: Match-level attributes (`match_id`, `season_id`, `match_date`, `venue_id`, `team1_id`, `team2_id`, `toss_winner_id`, `toss_decision`, `result_type`, `winner_team_id`, `is_super_over_tie`, `player_of_match_id`).
- **3 Fact Tables (Multi-Grain)**:
  - `fact_deliveries` *(Atomic grain: 1 ball)*: 295,732 deliveries with phase classification (`Powerplay`, `Middle`, `Death`), legal batting/bowling flags, bowler-conceded runs, and dismissal flags.
  - `fact_player_match_batting` *(Innings grain: 1 batter × 1 match innings)*: Handles not-out innings, `retired hurt`, and `0`-ball non-striker dismissals cleanly.
  - `fact_player_match_bowling` *(Spell grain: 1 bowler × 1 match innings)*: Pre-aggregates legal balls, overs, runs conceded, wickets, maidens/dots, and 3W/4W/5W haul flags.

---

## 2. Entity-Relationship (Star Schema) Diagram

![Star Schema Diagram](star_schema_diagram.png)

```mermaid
erDiagram
    DIM_SEASON ||--o{ DIM_MATCH : "hosts"
    DIM_VENUE ||--o{ DIM_MATCH : "played_at"
    DIM_TEAM ||--o{ DIM_MATCH : "team1 / team2 / winner"
    DIM_PLAYER ||--o{ DIM_MATCH : "player_of_match"

    DIM_MATCH ||--o{ FACT_DELIVERIES : "contains"
    DIM_PLAYER ||--o{ FACT_DELIVERIES : "batter / bowler / non_striker"
    DIM_TEAM ||--o{ FACT_DELIVERIES : "batting_team / bowling_team"

    DIM_MATCH ||--o{ FACT_PLAYER_MATCH_BATTING : "records"
    DIM_SEASON ||--o{ FACT_PLAYER_MATCH_BATTING : "season"
    DIM_PLAYER ||--o{ FACT_PLAYER_MATCH_BATTING : "batter"
    DIM_TEAM ||--o{ FACT_PLAYER_MATCH_BATTING : "batting_team / opponent"

    DIM_MATCH ||--o{ FACT_PLAYER_MATCH_BOWLING : "records"
    DIM_SEASON ||--o{ FACT_PLAYER_MATCH_BOWLING : "season"
    DIM_PLAYER ||--o{ FACT_PLAYER_MATCH_BOWLING : "bowler"
    DIM_TEAM ||--o{ FACT_PLAYER_MATCH_BOWLING : "bowling_team / opponent"

    DIM_SEASON {
        NUMBER season_id PK
        NUMBER season_year UK
        VARCHAR2 era_label
    }
    DIM_TEAM {
        NUMBER team_id PK
        VARCHAR2 team_canonical UK
        VARCHAR2 team_short
        NUMBER is_active
    }
    DIM_VENUE {
        NUMBER venue_id PK
        VARCHAR2 venue_canonical UK
        VARCHAR2 city_clean
        VARCHAR2 country
    }
    DIM_PLAYER {
        NUMBER player_id PK
        VARCHAR2 player_name UK
        VARCHAR2 primary_role
        NUMBER first_season
        NUMBER last_season
    }
    DIM_MATCH {
        NUMBER match_id PK
        NUMBER season_id FK
        DATE match_date
        NUMBER venue_id FK
        NUMBER team1_id FK
        NUMBER team2_id FK
        NUMBER winner_team_id FK
        VARCHAR2 result_type
        NUMBER is_super_over_tie
        NUMBER player_of_match_id FK
    }
    FACT_DELIVERIES {
        NUMBER delivery_id PK
        NUMBER match_id FK
        NUMBER season_id FK
        NUMBER innings_no
        NUMBER over_num
        NUMBER ball_num
        VARCHAR2 match_phase
        NUMBER batter_id FK
        NUMBER bowler_id FK
        NUMBER non_striker_id FK
        NUMBER batting_team_id FK
        NUMBER bowling_team_id FK
        NUMBER batsman_run
        NUMBER extras_run
        NUMBER bowler_conceded_run
        NUMBER is_legal_bat_ball
        NUMBER is_legal_bowl_ball
        NUMBER is_batter_dismissed
        NUMBER is_bowler_wicket
    }
    FACT_PLAYER_MATCH_BATTING {
        NUMBER match_id FK
        NUMBER innings_no PK
        NUMBER batter_id FK
        NUMBER season_id FK
        NUMBER batting_team_id FK
        NUMBER opponent_team_id FK
        NUMBER runs_scored
        NUMBER balls_faced
        NUMBER fours
        NUMBER sixes
        NUMBER dot_balls_faced
        NUMBER is_dismissed
        NUMBER is_not_out
        VARCHAR2 dismissal_kind
    }
    FACT_PLAYER_MATCH_BOWLING {
        NUMBER match_id FK
        NUMBER innings_no PK
        NUMBER bowler_id FK
        NUMBER season_id FK
        NUMBER bowling_team_id FK
        NUMBER opponent_team_id FK
        NUMBER legal_balls
        NUMBER runs_conceded
        NUMBER wickets_taken
        NUMBER dot_balls_bowled
        NUMBER wides_count
        NUMBER noballs_count
    }
```

---

## 3. Power BI Relationship & Slicer Notes

- In Power BI, set active `1:*` single-direction filter relationships from `dim_season`, `dim_team`, `dim_venue`, `dim_player`, and `dim_match` down to `fact_player_match_batting`, `fact_player_match_bowling`, and `fact_deliveries`.
- For the **Player Comparison** page, use two disconnected slicer tables (`dim_player_compare_a` and `dim_player_compare_b`) driven by `TREATAS` DAX measures so users can compare any two players simultaneously without cross-filtering interference.
- Drill-down hierarchy on visuals: `dim_season[season_year]` → `dim_match[match_label]` → `fact_player_match_batting[innings_no]`.
