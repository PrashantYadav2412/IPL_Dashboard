# Data Quality & Edge-Case Audit Report

**Dataset**: Kaggle / Cricsheet-Schema IPL Complete Dataset (`Match_Info.csv` & `Ball_By_Ball_Match_Data.csv`, 2008–2026)  
**Pipeline**: `scripts/clean_ipl_data.py`  
**Star-Schema Output**: `data/processed/` (`19` seasons, `15` canonical teams, `36` canonical venues, `811` players, `1,243` matches, `295,732` deliveries)

---

## 1. Raw Data Profiling Summary

| Check / Anomaly | Raw Count | Resolution Applied | Clean Result |
| :--- | :---: | :--- | :---: |
| **Missing `city` values** | `51` | Mapped from stadium (`Dubai International Cricket Stadium` → `Dubai`, `Sharjah Cricket Stadium` → `Sharjah`) | `0` nulls in `dim_venue[city_clean]` |
| **Missing `winner` values** | `25` | `16` Super Over tie matches resolved from `eliminator`; `9` `no result` matches preserved as `NULL` with `result_type = 'no result'` | `100%` of ties resolved (`is_super_over_tie = 1`) |
| **`player_of_match = 'N'` placeholder** | `9` | Replaced `'N'` / `'NA'` in `no result` matches with SQL `NULL` | `0` invalid player FK entries |
| **Franchise renames / duplicates** | `19` names | Consolidated into `15` canonical franchises (`Delhi Daredevils` → `DC`, `Kings XI Punjab` → `PBKS`, `Royal Challengers Bangalore` → `RCB`, `Rising Pune Supergiant` → `RPS`) | `15` canonical franchises |
| **Venue naming variants** | `60` strings | Standardized to `36` canonical stadium names (e.g., `Feroz Shah Kotla` + `Arun Jaitley Stadium, Delhi` → `Arun Jaitley Stadium`) | `36` canonical venues |
| **Hidden Super Over balls** | `175` balls | Raw CSV encoded Super Overs in `Innings 1/2` of tie matches; detected via 2nd over-reset (`seg >= 2`) and flagged `is_super_over = 1` | Excluded from official career/season aggregates |
| **Compound extra tags** | `28` rows | `byes,noballs` / `legbyes,noballs` / `penalty,wides`: only penalty runs charged to `bowler_conceded_run`; wides excluded from batter balls faced | Exact official bowler economy & batter SR |
| **Exact duplicate ball rows** | `0` | Verified via full-row deduplication check | `0` duplicate deliveries |

---

## 2. Cricket & SQL Edge Cases Handled

### 2.1 Not-Out & Retired-Hurt Innings
- **Total not-out innings**: `4,167` across `18,822` regular batting innings.
- **`retired hurt` (`19` events) vs `retired out` (`6` events)**: `retired hurt` is preserved as `is_dismissed = 0, is_not_out = 1` per ICC/IPL Laws; `retired out` is counted as a dismissal (`is_dismissed = 1`).
- **Undefeated career batters**: `53` players have `outs = 0` across their IPL careers. Both Oracle SQL (`NULLIF(outs, 0)`) and Power BI DAX (`DIVIDE(..., BLANK())`) return `NULL`/`BLANK()` for `batting_avg` instead of raising divide-by-zero errors.

### 2.2 Missing / Zero-Ball Data & Non-Striker Dismissals
- **Zero legal-ball innings (striker)**: `5` innings where a batter faced only wides (`balls_faced = 0`, `raw_deliveries > 0`).
- **Non-striker "diamond duck" dismissals**: `54` innings where a non-striker was `run out` without ever appearing in the `Batter` column (`raw_deliveries = 0, balls_faced = 0, is_dismissed = 1`). Grouping only on `Batter` would lose 54 dismissals and overstate batting averages; outer-joining dismissals ensures complete innings and dismissal accounting.
- **Zero-ball career batter**: `1` player with `balls_faced = 0` career-wide returns `NULL` for `strike_rate` (`NULLIF(balls_faced, 0)`).
- **Zero-wicket career bowlers**: `86` bowlers with `wickets = 0` return `NULL` for `bowling_avg` and `bowling_sr`.

### 2.3 Ties in Rank
- **All-Time Wickets Rank #5 Tie**: `R Ashwin` and `JJ Bumrah` are tied at `187` wickets (`RANK() = 5`, `DENSE_RANK() = 5`). Deterministic tie-breaking (`ROW_NUMBER()`) orders `R Ashwin` ahead on Economy (`7.20` vs `7.34`) while `JJ Bumrah` leads on Bowling Strike Rate (`19.42` vs `25.19`).
- **Season Top-5 Ties**: E.g., IPL 2024 featured a **5-way tie for Rank #4** in wickets (`T Natarajan`, `Harshit Rana`, `Avesh Khan`, `Arshdeep Singh`, `AD Russell` at `19` wickets each); IPL 2015 featured a **2-way tie for Rank #2** in runs (`AM Rahane` & `LMP Simmons` at `540` runs).
