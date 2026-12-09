# IPL Player Performance Dashboard (2008–2026)

End-to-end sports analytics project covering **19 IPL seasons (2008–2026)**, **1,243 matches**, **295,732 deliveries**, and **811 players** — built with **Python** (data cleaning & star-schema ETL), **Oracle SQL** (DDL, SQL*Loader, analytical views & tie-aware ranking queries), **Power BI** (DAX measures, theme, M query & 4-page blueprint), and a **self-contained interactive web dashboard**.

---

## Project Architecture & Deliverables

```
IPL_Dashboard/
├── data/
│   ├── raw/                          # Kaggle/Cricsheet-format CSVs (Match_Info.csv, Ball_By_Ball_Match_Data.csv)
│   └── processed/                    # Cleaned Star Schema CSVs + SQLite warehouse (ipl_analytics.db)
├── docs/
│   ├── 01_problem_statement_and_kpis.md
│   ├── 02_star_schema_er_diagram.md
│   └── star_schema_diagram.png
├── notebooks/
│   └── 01_ipl_data_cleaning_and_eda.ipynb
├── scripts/
│   ├── clean_ipl_data.py             # Main Python ETL, edge-case resolution & star-schema builder
│   ├── generate_schema_diagram.py    # Renders docs/star_schema_diagram.png
│   ├── build_dashboard_data.py       # Exports compact JSON for interactive dashboard
│   └── build_notebook.py             # Generates EDA notebook
├── sql/
│   ├── oracle/
│   │   ├── 01_ddl_star_schema.sql    # Oracle 19c/21c/23ai Star Schema DDL + indexes
│   │   ├── 02_load_data.sql          # External Table & SQL*Loader bulk load workflow
│   │   ├── 03_views_batting_bowling.sql # Career, Season, Phase views with NULLIF & RANK/DENSE_RANK
│   │   ├── 04_analytical_queries.sql # 5-player verification, ties, not-out & zero-ball checks
│   │   └── ctl/                      # SQL*Loader .ctl control files for all 8 tables
│   └── sqlite/
│       └── verify_sql_queries.py     # Local SQL verification harness against ipl_analytics.db
├── powerbi/
│   ├── dax_measures.dax              # Batting, Bowling, Phase & TREATAS Player Comparison DAX
│   ├── ipl_theme.json                # Dark & Gold IPL Broadcast Power BI theme
│   ├── power_query_m_load.pq         # Power Query M import script
│   └── POWERBI_BUILD_GUIDE.md        # Step-by-step guide to compile IPL_Performance_Dashboard.pbix
├── dashboard/
│   ├── ipl_dashboard.html            # Standalone interactive 4-page dashboard (slicers, drill-down, player compare)
│   └── dashboard_data.json           # Pre-aggregated dashboard payload
├── reports/
│   ├── data_quality_report.md        # Anomaly & cricket edge-case audit
│   ├── verification_5_players.md     # Official stats comparison for 5 batters & 5 bowlers
│   ├── insights_summary.md           # Key era, phase & player findings (2008–2026)
│   └── dq_metrics.json
└── tests/
    └── test_cleaning_pipeline.py     # 8 automated data-integrity & edge-case unit tests
```

---

## Key Edge Cases Solved

1. **Super Over Separation (`175` balls)**: Raw ball logs stored Super Over deliveries inside `Innings 1/2` of the `16` tied matches. Separating the 2nd over-reset segment (`is_super_over = 1`) ensures official IPL batting & bowling totals match official records.
2. **Not-Out & Retired-Hurt Innings (`4,167` not-outs, `19` retired hurt)**: `retired hurt` is preserved as Not Out (`is_dismissed = 0`), while `retired out` (`6` cases) counts as a dismissal. Undefeated career batters (`53` players with `0` dismissals) return `NULL` / `BLANK()` for batting average via `NULLIF(outs, 0)` / `DIVIDE(..., BLANK())`.
3. **Missing / Zero-Ball Data (`5` striker 0-ball + `54` non-striker diamond ducks)**: Outer-joining dismissals captures non-striker run-outs where the player faced zero balls, and `NULLIF(balls_faced, 0)` prevents division-by-zero in strike rate.
4. **Compound Extras (`28` rows)**: `byes,noballs`, `legbyes,noballs`, and `penalty,wides` properly isolate bowler-conceded penalty runs from team extras.
5. **Ties in Rank**: Uses `RANK()`, `DENSE_RANK()`, and deterministic tie-breakers (`ROW_NUMBER()`) — e.g., **R Ashwin & JJ Bumrah** tied at Rank `#5` (`187` wickets) and the IPL 2024 5-way tie at Rank `#4` (`19` wickets).

---

## 5-Player Official Verification Summary

- **Batters**: `V Kohli` (`9,336` runs, `40.42` avg, `134.80` SR), `RG Sharma` (`7,329` runs, `132.92` SR), `S Dhawan` (`6,769` runs, `127.14` SR), `DA Warner` (`6,565` runs, `40.52` avg, `139.77` SR), `SK Raina` (`5,528` runs, `32.52` avg, `136.73` SR).
- **Bowlers**: `YS Chahal` (`233` wkts, `8.05` econ), `B Kumar` (`226` wkts, `7.71` econ), `SP Narine` (`207` wkts, `6.79` econ), `R Ashwin` (`187` wkts, `7.20` econ — tied `#5`), `JJ Bumrah` (`187` wkts, `7.34` econ — tied `#5`).

See [verification_5_players.md](reports/verification_5_players.md) for the complete audit table.

---

## Quickstart

```powershell
# 1. Run Python cleaning & star-schema build (generates CSVs, SQLite DB & metrics)
python scripts/clean_ipl_data.py

# 2. Run automated data-integrity unit tests
python -m unittest discover -s tests -v

# 3. Verify SQL ranking, tie-breaking, and edge-case queries
python sql/sqlite/verify_sql_queries.py

# 4. Open interactive dashboard in your browser
start dashboard/ipl_dashboard.html
```

To build the `.pbix` file in **Microsoft Power BI Desktop**, follow [powerbi/POWERBI_BUILD_GUIDE.md](powerbi/POWERBI_BUILD_GUIDE.md). To deploy to **Oracle Database**, execute [sql/oracle/01_ddl_star_schema.sql](sql/oracle/01_ddl_star_schema.sql), load via [sql/oracle/02_load_data.sql](sql/oracle/02_load_data.sql), and create views via [sql/oracle/03_views_batting_bowling.sql](sql/oracle/03_views_batting_bowling.sql).
