# Problem Statement & KPI Definitions — IPL Player Performance Dashboard

## 1. Problem Statement

Franchise analysts, coaches, fantasy sports teams, and cricket broadcasters evaluate Indian Premier League (IPL) players across 19 seasons (2008–2026, 1,243 matches, 295,732 ball-by-ball deliveries). Raw ball-by-ball cricket logs cannot be directly used for reliable player leaderboards or comparison dashboards because of recurring data and domain edge cases:

1. **Not-out & retired-hurt innings**: Batting average divides runs by *dismissals*, not innings. Unbeaten innings (`not out`), `retired hurt` (non-dismissal), and undefeated careers (`0` dismissals) cause divide-by-zero errors or understated averages if computed naively.
2. **Missing / zero-ball innings**: Batters dismissed at the non-striker's end (`diamond duck`, 54 cases) never appear in the `Batter` column, while batters facing only wides (5 cases) record `0` legal balls faced. Naive `GROUP BY Batter` queries drop non-striker dismissals and crash on `Runs / 0` strike rate calculations.
3. **Compound extras & bowler attribution**: Compound extra tags (`byes,noballs`, `legbyes,noballs`, `penalty,wides`) mix bowler-conceded penalty runs with non-bowler byes/leg-byes.
4. **Franchise & venue renames + missing metadata**: Teams (`Delhi Daredevils` → `Delhi Capitals`, `Kings XI Punjab` → `Punjab Kings`, `Royal Challengers Bangalore` → `Royal Challengers Bengaluru`, `Rising Pune Supergiant` → `Rising Pune Supergiants`), stadiums (60 raw venue strings), null cities in UAE (`Dubai`, `Sharjah` — 51 matches), `'N'` placeholder in `player_of_match` (9 no-result matches), and tied matches resolved via Super Over (`eliminator`).
5. **Ranking ties**: Multiple players frequently tie on seasonal or career runs/wickets; dashboards must distinguish `RANK()` (standard competition rank) vs `DENSE_RANK()` vs deterministic tie-breakers.

**Objective**: Build a reproducible end-to-end analytics pipeline—Python cleaning & profiling, Oracle SQL star-schema warehouse & analytical views, official stats verification for 5 sample batters and 5 sample bowlers, and an interactive Power BI / web dashboard featuring season top-performer cards, slicers, Season → Match → Innings drill-down, and side-by-side player comparison.

---

## 2. Official KPI Definitions & Formulas

### 2.1 Batting KPIs

| KPI | Definition / Formula | Edge-Case Rule |
| :--- | :--- | :--- |
| **Matches (`matches`)** | Distinct `match_id` where player appeared in `team1_players`/`team2_players` or recorded a ball event | Counted once per match |
| **Innings (`innings`)** | Distinct `(match_id, innings_no)` where player appeared as `Batter` or was dismissed as `NonStriker` | Includes 0-ball non-striker dismissals (54 cases) |
| **Runs (`runs`)** | $\sum \text{batsman\_run}$ across regular IPL innings (`innings IN (1, 2)`) | Includes runs in `no result` matches per official IPL scoring; excludes Super Overs |
| **Balls Faced (`balls_faced`)** | Count of deliveries where player is `Batter` AND `extra_type` does NOT contain `wides` | Includes `noballs` (and `byes,noballs`, `legbyes,noballs`); excludes `wides` & `penalty,wides` |
| **Dismissals (`outs`)** | Count of deliveries where `player_out = player` AND `dismissal_kind NOT IN ('retired hurt')` | `retired hurt` = Not Out; `retired out` = Out; includes non-striker `run out` |
| **Not Outs (`not_outs`)** | $\text{innings} - \text{outs}$ | Bounded $\ge 0$ |
| **Batting Average (`batting_avg`)** | $\frac{\text{runs}}{\text{outs}}$ | Returns `NULL` when $\text{outs} = 0$ (`NULLIF(outs, 0)`) |
| **Strike Rate (`strike_rate`)** | $\frac{\text{runs} \times 100}{\text{balls\_faced}}$ | Returns `NULL` when $\text{balls\_faced} = 0$ (`NULLIF(balls_faced, 0)`) |
| **Highest Score (`high_score`)** | $\max(\text{innings\_runs})$ with `*` suffix if unbeaten in that innings | Tie broken in favor of not-out score |
| **50s / 100s** | Count of innings with $50 \le \text{innings\_runs} < 100$ / $\text{innings\_runs} \ge 100$ | Standard IPL convention (100s not double-counted in 50s) |
| **Boundary Runs % (`boundary_pct`)** | $\frac{(4 \times \text{fours} + 6 \times \text{sixes}) \times 100}{\text{runs}}$ | `NULL` when $\text{runs} = 0$; excludes non-boundary 4s/6s via `batsman_run IN (4, 6)` |
| **Dot Ball % (`dot_pct_bat`)** | $\frac{\text{dot\_balls\_faced} \times 100}{\text{balls\_faced}}$ | Legal batting deliveries with `batsman_run = 0` |

### 2.2 Bowling KPIs

| KPI | Definition / Formula | Edge-Case Rule |
| :--- | :--- | :--- |
| **Legal Balls Bowled (`legal_balls`)** | Deliveries where `extra_type` contains neither `wides` nor `noballs` | Includes `byes` & `legbyes`; excludes `penalty,wides`, `byes,noballs`, `legbyes,noballs` |
| **Overs (`overs_display`)** | $\lfloor \frac{\text{legal\_balls}}{6} \rfloor + \frac{\text{legal\_balls} \bmod 6}{10}$ | Cricket notation (e.g., `19.4` = 19 overs, 4 balls) |
| **Runs Conceded (`runs_conceded`)** | $\sum (\text{batsman\_run} + \text{bowler\_extra\_runs})$ | Includes `wides` & `noballs` penalty (`1` run on `byes,noballs`/`legbyes,noballs`); excludes `byes`, `legbyes`, `penalty` |
| **Wickets (`wickets`)** | Count where `dismissal_kind IN ('caught','bowled','lbw','caught and bowled','stumped','hit wicket')` | Excludes `run out`, `retired hurt`, `retired out`, `obstructing the field` |
| **Economy Rate (`economy_rate`)** | $\frac{\text{runs\_conceded}}{\text{legal\_balls} / 6.0}$ | `NULL` when $\text{legal\_balls} = 0$ |
| **Bowling Average (`bowling_avg`)** | $\frac{\text{runs\_conceded}}{\text{wickets}}$ | `NULL` when $\text{wickets} = 0$ |
| **Bowling Strike Rate (`bowling_sr`)** | $\frac{\text{legal\_balls}}{\text{wickets}}$ | `NULL` when $\text{wickets} = 0$ |
| **3W / 4W / 5W Hauls** | Innings with $\ge 3$ / $\ge 4$ / $\ge 5$ bowler wickets | Computed at `(match_id, innings_no, bowler)` grain |

### 2.3 Ranking & Tie-Breaking Specification

- **Competition Rank (`RANK()`)**: Used for official awards/cards (e.g., two players tied at 187 wickets both show Rank `5`, next shows Rank `7`).
- **Dense Rank (`DENSE_RANK()`)**: Used for leaderboard tiers without skipped ranks.
- **Deterministic Sort / Tie-Break (`ROW_NUMBER()`)**:
  - **Batting**: `runs DESC, batting_avg DESC NULLS LAST, strike_rate DESC NULLS LAST, player_name ASC`
  - **Bowling**: `wickets DESC, economy_rate ASC NULLS LAST, bowling_sr ASC NULLS LAST, player_name ASC`

---

## 3. Target Dashboard Scope & Acceptance Criteria

1. **5-Player Official Verification**: Career runs, batting average, strike rate (and bowling wickets, economy, average) verified against official IPL records for 5 sample batters (`V Kohli`, `RG Sharma`, `S Dhawan`, `DA Warner`, `SK Raina`) and 5 sample bowlers (`YS Chahal`, `B Kumar`, `SP Narine`, `JJ Bumrah`, `R Ashwin`).
2. **Top Performers by Season**: Orange Cap (batting) & Purple Cap (bowling) leaderboards for every season (2008–2026) with tied-rank support.
3. **Slicers & Drill-Down**: Interactive filters by Season, Canonical Team, Venue/City, Match Phase (`Powerplay`, `Middle`, `Death`), and drill-down from `Season` → `Match` → `Innings / Player Card`.
4. **Player Comparison Page**: Side-by-side comparison of any two players (batting, bowling, phase splits, season trajectory).
