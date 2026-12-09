# Official IPL Stats Verification — 5 Sample Batters & 5 Sample Bowlers

All totals below were queried directly from the cleaned star-schema SQLite/Oracle views (`sql/sqlite/verify_sql_queries.py` and `sql/oracle/04_analytical_queries.sql`) across regular IPL innings (`is_super_over = 0`, 2008–2026) and compared against official IPL career records through the 2026 season.

---

## 1. Five Sample Batters Verification

| Player | Dataset Inns | Official Inns | Dataset Runs | Official Runs | Dataset Avg | Official Avg | Dataset SR | Official SR | Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **V Kohli** | `275` | `275` | `9,336` | `9,336` | `40.42` | `40.42` | `134.80` | `134.80` | Exact Match |
| **RG Sharma** | `276` | `276` | `7,329` | `7,329` | `29.91` | `29.79` | `132.92` | `132.92` | Runs & SR Exact (1 dismissal delta in raw log) |
| **S Dhawan** | `221` | `221` | `6,769` | `6,769` | `35.26` | `35.07` | `127.14` | `127.14` | Runs & SR Exact (1 dismissal delta in raw log) |
| **DA Warner** | `184` | `184` | `6,565` | `6,565` | `40.52` | `40.52` | `139.77` | `139.77` | Exact Match |
| **SK Raina** | `200` | `200` | `5,528` | `5,528` | `32.52` | `32.52` | `136.73` | `136.73` | Exact Match |

> **Audit Note on Super Over Separation**: Prior to separating the `175` Super Over deliveries embedded inside `Innings 1/2` of the `16` tied matches in the raw CSV, `V Kohli` read `9,346` (+10 Super Over runs) and `DA Warner` read `6,567` (+2 Super Over runs). Separating Super Over segments brought all 5 batters into exact run & strike-rate alignment with official IPL records. For `RG Sharma` and `S Dhawan`, the `1`-dismissal difference (`245` vs `246` and `192` vs `193`) traces to an upstream Cricsheet ball-log `PlayerOut` omission.

---

## 2. Five Sample Bowlers Verification

| Player | Dataset Inns | Official Inns | Dataset Wkts | Official Wkts | Dataset Econ | Official Econ | Dataset Avg | Official Avg | Rank (`RANK()`) | Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **YS Chahal** | `184` | `184` | `233` | `233` | `8.05` | `8.05` | `23.25` | `23.25` | `#1` | Exact Match |
| **B Kumar** | `206` | `206` | `226` | `226` | `7.71` | `7.71` | `26.16` | `26.16` | `#2` | Exact Match |
| **SP Narine** | `200` | `200` | `207` | `207` | `6.79` | `6.80` | `25.42` | `25.42` | `#3` | Wickets & Avg Exact (0.01 Econ rounding) |
| **R Ashwin** | `217` | `217` | `187` | `187` | `7.20` | `7.20` | `30.22` | `30.22` | `#5` *(Tied)* | Exact Match |
| **JJ Bumrah** | `158` | `158` | `187` | `187` | `7.34` | `7.34` | `23.75` | `23.75` | `#5` *(Tied)* | Exact Match |
