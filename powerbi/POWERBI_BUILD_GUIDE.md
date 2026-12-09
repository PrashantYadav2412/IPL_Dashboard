# Power BI Desktop Build Guide (`IPL_Performance_Dashboard.pbix`)

> **Note:** A `.pbix` file contains a proprietary VertiPaq compressed binary data model compiled by Microsoft Power BI Desktop. Use the cleaned star-schema CSVs in `data/processed/`, `powerbi/dax_measures.dax`, `powerbi/ipl_theme.json`, and the 4-page blueprint below to build and save `powerbi/IPL_Performance_Dashboard.pbix` in under 10 minutes (or connect directly to your Oracle schema using `sql/oracle/`).

---

## 1. Import Data & Apply Theme

1. Open **Power BI Desktop** → **Get Data** → **Text/CSV** (or **Oracle Database** pointing to the views in `sql/oracle/03_views_batting_bowling.sql`).
2. Import:
   - `dim_season.csv`
   - `dim_team.csv`
   - `dim_venue.csv`
   - `dim_player.csv`
   - `dim_match.csv`
   - `fact_player_match_batting.csv`
   - `fact_player_match_bowling.csv`
   - `fact_deliveries.csv`
3. Create two disconnected comparison tables (**Modeling → New Table**):
   ```dax
   dim_player_compare_a = DISTINCT(dim_player[player_name])
   dim_player_compare_b = DISTINCT(dim_player[player_name])
   ```
4. Apply `powerbi/ipl_theme.json` via **View → Themes → Browse for themes**.
5. Paste measures from `powerbi/dax_measures.dax` into a dedicated `_Measures` table.

---

## 2. Star-Schema Relationships (Model View)

- `dim_season[season_id]` `1:*` `dim_match[season_id]` (Active)
- `dim_venue[venue_id]` `1:*` `dim_match[venue_id]` (Active)
- `dim_match[match_id]` `1:*` `fact_player_match_batting[match_id]` (Active)
- `dim_match[match_id]` `1:*` `fact_player_match_bowling[match_id]` (Active)
- `dim_match[match_id]` `1:*` `fact_deliveries[match_id]` (Active)
- `dim_player[player_id]` `1:*` `fact_player_match_batting[batter_id]` (Active)
- `dim_player[player_id]` `1:*` `fact_player_match_bowling[bowler_id]` (Active)
- `dim_team[team_id]` `1:*` `fact_player_match_batting[batting_team_id]` (Active)
- `dim_team[team_id]` `1:*` `fact_player_match_bowling[bowling_team_id]` (Active)
- `dim_player_compare_a` and `dim_player_compare_b`: **Unconnected** (filtered via `TREATAS` measures).

---

## 3. Dashboard Page Blueprint (4 Pages)

### Page 1: Executive Overview & Top Performers by Season
- **Slicers (Top/Left)**: `dim_season[season_year]`, `dim_season[era_label]`, `dim_team[team_canonical]`, `dim_venue[city_clean]`.
- **KPI Cards**: Total Matches, Total Runs, Total Wickets, Overall Strike Rate, Overall Economy.
- **Orange & Purple Cap Season Table**: `season_year`, `player_name`, `Total Runs`, `Batting Average`, `Batting Strike Rate`, `Batting Runs Rank (Tie-Aware)`.
- **Drill-Down Hierarchy Visual**: Matrix / Clustered Bar with `dim_season[season_year]` → `dim_match[match_label]` → `fact_player_match_batting[innings_no]` so clicking any season drills down to individual matches and player innings.

### Page 2: Batting & Bowling Player Cards
- **Player Slicer**: `dim_player[player_name]` (Single-select dropdown with search).
- **Player Card Visuals (New Card Visual)**: Matches, Innings, Runs, Highest Score (`Highest Score Display`), Batting Average, Strike Rate, 50s/100s, Wickets, Economy Rate, Bowling Average.
- **Season Trajectory Combo Chart**: `season_year` on X-axis, `Total Runs` (Columns) + `Batting Strike Rate` (Line).
- **Phase Breakdown Donut/Bar**: `fact_deliveries[match_phase]` (`Powerplay`, `Middle`, `Death`) vs `Phase Strike Rate` & `Phase Economy Rate`.

### Page 3: Side-by-Side Player Comparison Page
- **Left Slicer**: `dim_player_compare_a[player_name]` (e.g., `V Kohli`).
- **Right Slicer**: `dim_player_compare_b[player_name]` (e.g., `RG Sharma`).
- **Comparison Multi-Row Cards**: `[Player A Runs]` vs `[Player B Runs]`, `[Player A Batting Avg]` vs `[Player B Batting Avg]`, `[Player A Strike Rate]` vs `[Player B Strike Rate]`, `[Player A Wickets]` vs `[Player B Wickets]`, `[Player A Economy]` vs `[Player B Economy]`.
- **Season-by-Season Overlay Line Chart**: `dim_season[season_year]` on X-axis comparing `[Player A Runs]` and `[Player B Runs]`.

### Page 4: Data Quality & Edge-Case Audit
- Cards & tables highlighting: Undefeated batters (`Batting Average = BLANK()`), Zero-ball / Non-striker dismissals (`Batting Strike Rate = BLANK()`), Tied Season Ranks (e.g., 2019 Purple Cap tie: `Imran Tahir` & `K Rabada` at 26 wickets).

---

## 4. Save

Save as `powerbi/IPL_Performance_Dashboard.pbix`.
