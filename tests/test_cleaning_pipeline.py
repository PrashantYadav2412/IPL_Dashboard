"""Unit and data-integrity tests for the IPL cleaning pipeline & star schema."""
import sqlite3
import unittest
from pathlib import Path
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = ROOT_DIR / "data" / "processed"
DB_PATH = PROC_DIR / "ipl_analytics.db"


class TestIPLStarSchema(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conn = sqlite3.connect(DB_PATH)
        cls.dim_match = pd.read_csv(PROC_DIR / "dim_match.csv")
        cls.dim_team = pd.read_csv(PROC_DIR / "dim_team.csv")
        cls.dim_venue = pd.read_csv(PROC_DIR / "dim_venue.csv")
        cls.dim_player = pd.read_csv(PROC_DIR / "dim_player.csv")
        cls.fact_bat = pd.read_csv(PROC_DIR / "fact_player_match_batting.csv")
        cls.fact_bowl = pd.read_csv(PROC_DIR / "fact_player_match_bowling.csv")
        cls.career_bat = pd.read_csv(PROC_DIR / "agg_player_career_batting.csv")
        cls.career_bowl = pd.read_csv(PROC_DIR / "agg_player_career_bowling.csv")

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()

    def test_no_missing_cities_or_venues(self):
        self.assertEqual(self.dim_venue["city_clean"].isna().sum(), 0)
        self.assertEqual(self.dim_venue["venue_canonical"].isna().sum(), 0)
        self.assertEqual(self.dim_match["venue_id"].isna().sum(), 0)

    def test_canonical_teams_consolidated(self):
        # 19 raw team names consolidate to 15 canonical franchises
        self.assertEqual(len(self.dim_team), 15)
        self.assertNotIn("Delhi Daredevils", set(self.dim_team["team_canonical"]))
        self.assertNotIn("Kings XI Punjab", set(self.dim_team["team_canonical"]))

    def test_super_over_ties_have_winners(self):
        ties = self.dim_match[self.dim_match["is_super_over_tie"] == 1]
        self.assertGreater(len(ties), 0)
        self.assertEqual(ties["winner_team_id"].isna().sum(), 0)

    def test_retired_hurt_not_counted_as_dismissal(self):
        rh = self.fact_bat[self.fact_bat["dismissal_kind"] == "retired hurt"]
        self.assertTrue((rh["is_dismissed"] == 0).all())
        self.assertTrue((rh["is_not_out"] == 1).all())

    def test_zero_ball_and_non_striker_dismissals_handled(self):
        # Zero-ball innings exist and have NULL strike_rate rather than Inf
        zero_ball_players = self.career_bat[self.career_bat["balls_faced"] == 0]
        self.assertGreater(len(zero_ball_players), 0)
        self.assertTrue(zero_ball_players["strike_rate"].isna().all())

        # Non-striker diamond duck dismissals included in fact_player_match_batting
        diamond_ducks = self.fact_bat[self.fact_bat["raw_deliveries"] == 0]
        self.assertGreater(len(diamond_ducks), 0)
        self.assertTrue((diamond_ducks["is_dismissed"] == 1).all())

    def test_undefeated_batters_have_null_avg(self):
        undefeated = self.career_bat[self.career_bat["outs"] == 0]
        self.assertGreater(len(undefeated), 0)
        self.assertTrue(undefeated["batting_avg"].isna().all())

    def test_zero_wicket_bowlers_have_null_avg_and_sr(self):
        zero_wkts = self.career_bowl[self.career_bowl["wickets"] == 0]
        self.assertGreater(len(zero_wkts), 0)
        self.assertTrue(zero_wkts["bowling_avg"].isna().all())
        self.assertTrue(zero_wkts["bowling_sr"].isna().all())

    def test_five_sample_batters_and_bowlers_present(self):
        for p in ["V Kohli", "RG Sharma", "S Dhawan", "DA Warner", "SK Raina"]:
            row = self.career_bat[self.career_bat["player_name"] == p]
            self.assertEqual(len(row), 1)
            self.assertGreater(row.iloc[0]["runs"], 5500)
        for p in ["YS Chahal", "B Kumar", "SP Narine", "JJ Bumrah", "R Ashwin"]:
            row = self.career_bowl[self.career_bowl["player_name"] == p]
            self.assertEqual(len(row), 1)
            self.assertGreaterEqual(row.iloc[0]["wickets"], 185)


if __name__ == "__main__":
    unittest.main()
