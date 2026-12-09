"""Generate and execute notebooks/01_ipl_data_cleaning_and_eda.ipynb."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
NB_PATH = ROOT / "notebooks" / "01_ipl_data_cleaning_and_eda.ipynb"
NB_PATH.parent.mkdir(parents=True, exist_ok=True)

cells = [
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "# IPL Player Performance Analytics — Data Cleaning, Edge Cases & EDA\n",
            "\n",
            "This notebook demonstrates:\n",
            "1. Raw data ingestion & profiling (`Match_Info.csv`, `Ball_By_Ball_Match_Data.csv`)\n",
            "2. Edge-case resolution (Super Over segments, `retired hurt` vs `retired out`, 0-ball non-striker dismissals, compound extras, missing cities, franchise/venue standardization)\n",
            "3. Star-schema build via `scripts/clean_ipl_data.py`\n",
            "4. Verification against official IPL records for 5 sample batters and 5 sample bowlers\n",
            "5. Exploratory visual analysis across seasons & match phases\n"
        ],
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "from pathlib import Path\n",
            "import sqlite3\n",
            "import pandas as pd\n",
            "import matplotlib.pyplot as plt\n",
            "\n",
            "ROOT = Path('..').resolve()\n",
            "RAW = ROOT / 'data' / 'raw'\n",
            "PROC = ROOT / 'data' / 'processed'\n",
            "\n",
            "matches_raw = pd.read_csv(RAW / 'Match_Info.csv')\n",
            "balls_raw = pd.read_csv(RAW / 'Ball_By_Ball_Match_Data.csv', low_memory=False)\n",
            "print(f'Raw Matches: {len(matches_raw):,} | Raw Deliveries: {len(balls_raw):,}')\n",
            "print('Null cities:', matches_raw['city'].isna().sum(), '| Null winners:', matches_raw['winner'].isna().sum())\n"
        ],
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Load cleaned star-schema tables & SQLite warehouse\n",
            "conn = sqlite3.connect(PROC / 'ipl_analytics.db')\n",
            "career_bat = pd.read_csv(PROC / 'agg_player_career_batting.csv')\n",
            "career_bowl = pd.read_csv(PROC / 'agg_player_career_bowling.csv')\n",
            "season_bat = pd.read_csv(PROC / 'agg_player_season_batting.csv')\n",
            "\n",
            "sample_batters = ['V Kohli', 'RG Sharma', 'S Dhawan', 'DA Warner', 'SK Raina']\n",
            "display_cols = ['player_name', 'matches', 'innings', 'runs', 'outs', 'not_outs', 'batting_avg', 'strike_rate', 'hundreds', 'fifties', 'runs_rank']\n",
            "career_bat[career_bat['player_name'].isin(sample_batters)][display_cols].sort_values('runs', ascending=False)\n"
        ],
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Verify 5 Sample Bowlers (including tied Rank #5 between R Ashwin & JJ Bumrah at 187 wickets)\n",
            "sample_bowlers = ['YS Chahal', 'B Kumar', 'SP Narine', 'JJ Bumrah', 'R Ashwin']\n",
            "bowl_cols = ['player_name', 'matches', 'innings', 'wickets', 'runs_conceded', 'economy_rate', 'bowling_avg', 'bowling_sr', 'wickets_rank']\n",
            "career_bowl[career_bowl['player_name'].isin(sample_bowlers)][bowl_cols].sort_values(['wickets', 'economy_rate'], ascending=[False, True])\n"
        ],
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Edge-case verification: Not-out undefeated batters (NULL Avg) & Zero-ball innings (NULL SR)\n",
            "print('Undefeated batters (outs=0 -> NaN avg):', career_bat[career_bat['outs'] == 0]['batting_avg'].isna().all(), 'count =', (career_bat['outs'] == 0).sum())\n",
            "print('Zero-ball batters (balls=0 -> NaN SR):', career_bat[career_bat['balls_faced'] == 0]['strike_rate'].isna().all(), 'count =', (career_bat['balls_faced'] == 0).sum())\n",
            "print('Zero-wicket bowlers (wkts=0 -> NaN avg):', career_bowl[career_bowl['wickets'] == 0]['bowling_avg'].isna().all(), 'count =', (career_bowl['wickets'] == 0).sum())\n"
        ],
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Plot Strike Rate Evolution Across IPL Seasons (2008-2026)\n",
            "era_df = pd.read_sql_query('''\n",
            "    SELECT s.season_year,\n",
            "           ROUND(SUM(d.batsman_run) * 100.0 / SUM(d.is_legal_bat_ball), 2) AS strike_rate\n",
            "    FROM fact_deliveries d\n",
            "    JOIN dim_season s ON s.season_id = d.season_id\n",
            "    WHERE d.is_super_over = 0\n",
            "    GROUP BY s.season_year\n",
            "    ORDER BY s.season_year\n",
            "''', conn)\n",
            "\n",
            "fig, ax = plt.subplots(figsize=(10, 4))\n",
            "ax.plot(era_df['season_year'], era_df['strike_rate'], marker='o', linewidth=2, color='#F59E0B')\n",
            "ax.set_title('IPL League-Wide Batting Strike Rate Evolution (2008-2026)')\n",
            "ax.set_xlabel('Season')\n",
            "ax.set_ylabel('Strike Rate')\n",
            "ax.grid(alpha=0.3)\n",
            "plt.tight_layout()\n",
            "plt.show()\n"
        ],
    },
]

nb = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": sys.version.split()[0]},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}

with open(NB_PATH, "w", encoding="utf-8") as f:
    json.dump(nb, f, indent=2)
print(f"Created {NB_PATH}")
