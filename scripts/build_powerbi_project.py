"""
Generate a complete, Power BI Desktop-ready Power BI Project (.pbip)
under powerbi/ using the cleaned Star Schema CSVs, DAX measures, and IPL theme.
"""
import json
import re
import shutil
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC_DIR = ROOT / "data" / "processed"
PBI_DIR = ROOT / "powerbi"
PROJECT_NAME = "IPL_Performance_Dashboard"


def parse_dax_measures(dax_path: Path) -> list[dict]:
    """Parse `Measure Name = <DAX expression>` blocks from powerbi/dax_measures.dax."""
    lines = dax_path.read_text(encoding="utf-8").splitlines()
    measures = []
    cur_name = None
    cur_expr = []
    header_re = re.compile(r"^([A-Za-z0-9 ()%/\-]+?)\s*=\s*(.*)$")

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("//"):
            continue
        m = header_re.match(line)
        # Only treat as new measure header if top-level (no leading spaces) and not inside VAR/RETURN
        if m and not line.startswith(" ") and not line.startswith("\t") and not stripped.startswith("VAR ") and not stripped.startswith("RETURN"):
            if cur_name is not None:
                measures.append({
                    "name": cur_name,
                    "expression": "\n".join(cur_expr).strip(),
                })
            cur_name = m.group(1).strip()
            cur_expr = [m.group(2)] if m.group(2) else []
        elif cur_name is not None:
            cur_expr.append(line)

    if cur_name is not None:
        measures.append({
            "name": cur_name,
            "expression": "\n".join(cur_expr).strip(),
        })
    return measures


def m_csv_expression(csv_name: str, columns: list[tuple[str, str, bool]]) -> list[str]:
    """
    Build a Power Query M expression that reads CSV_NAME from data/processed
    and safely converts integer/float/date/text columns (handling nullable '2.0' ints).
    columns: list of (col_name, tmdl_type, is_nullable_float_int)
    """
    base_folder = str(PROC_DIR).replace("\\", "\\\\") + "\\\\"
    first_pass = []
    second_pass = []
    for col, dtype, nullable_float_int in columns:
        if dtype == "int64":
            if nullable_float_int:
                first_pass.append(f'{{"{col}", type number}}')
                second_pass.append(f'{{"{col}", Int64.Type}}')
            else:
                first_pass.append(f'{{"{col}", Int64.Type}}')
        elif dtype == "double":
            first_pass.append(f'{{"{col}", type number}}')
        elif dtype == "dateTime":
            first_pass.append(f'{{"{col}", type date}}')
        else:
            first_pass.append(f'{{"{col}", type text}}')

    lines = [
        "let",
        f'    Source = Csv.Document(File.Contents("{base_folder}{csv_name}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
        '    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
        f'    Typed1 = Table.TransformColumnTypes(Promoted, {{{", ".join(first_pass)}}}, "en-US")',
    ]
    if second_pass:
        lines[-1] += ","
        lines.append(f'    Typed2 = Table.TransformColumnTypes(Typed1, {{{", ".join(second_pass)}}}, "en-US")')
        lines.extend(["in", "    Typed2"])
    else:
        lines.extend(["in", "    Typed1"])
    return lines


def build_table(name: str, csv_name: str, columns: list[tuple[str, str, bool]]) -> dict:
    cols = []
    for col_name, dtype, _ in columns:
        col_def = {
            "name": col_name,
            "dataType": dtype,
            "sourceColumn": col_name,
        }
        if dtype in ("int64", "double") and (col_name.endswith("_id") or col_name in ("season_year", "innings_no", "over_num", "ball_num")):
            col_def["summarizeBy"] = "none"
        cols.append(col_def)

    return {
        "name": name,
        "columns": cols,
        "partitions": [
            {
                "name": f"{name}_partition",
                "mode": "import",
                "source": {
                    "type": "m",
                    "expression": m_csv_expression(csv_name, columns),
                },
            }
        ],
    }


def build_model_bim(measures: list[dict]) -> dict:
    # Exact schema matching data/processed/*.csv
    table_specs = [
        ("dim_season", "dim_season.csv", [
            ("season_id", "int64", False),
            ("season_year", "int64", False),
            ("era_label", "string", False),
            ("total_matches", "int64", False),
            ("orange_cap_player", "string", False),
            ("purple_cap_player", "string", False),
        ]),
        ("dim_team", "dim_team.csv", [
            ("team_id", "int64", False),
            ("team_canonical", "string", False),
            ("team_short", "string", False),
            ("is_active", "int64", False),
            ("legacy_names", "string", False),
        ]),
        ("dim_venue", "dim_venue.csv", [
            ("venue_id", "int64", False),
            ("venue_canonical", "string", False),
            ("city_clean", "string", False),
            ("country", "string", False),
            ("raw_variants_count", "int64", False),
        ]),
        ("dim_player", "dim_player.csv", [
            ("player_id", "int64", False),
            ("player_name", "string", False),
            ("primary_role", "string", False),
            ("first_season", "int64", True),
            ("last_season", "int64", True),
        ]),
        ("dim_match", "dim_match.csv", [
            ("match_id", "int64", False),
            ("season_id", "int64", False),
            ("season_year", "int64", False),
            ("match_date", "dateTime", False),
            ("venue_id", "int64", False),
            ("team1_id", "int64", False),
            ("team2_id", "int64", False),
            ("toss_winner_id", "int64", True),
            ("toss_decision", "string", False),
            ("result_type", "string", False),
            ("winner_team_id", "int64", True),
            ("is_super_over_tie", "int64", False),
            ("player_of_match_id", "int64", True),
            ("match_label", "string", False),
        ]),
        ("fact_player_match_batting", "fact_player_match_batting.csv", [
            ("match_id", "int64", False),
            ("innings_no", "int64", False),
            ("batter_id", "int64", False),
            ("season_id", "int64", False),
            ("batting_team_id", "int64", False),
            ("opponent_team_id", "int64", False),
            ("runs_scored", "int64", False),
            ("balls_faced", "int64", False),
            ("fours", "int64", False),
            ("sixes", "int64", False),
            ("dot_balls_faced", "int64", False),
            ("raw_deliveries", "int64", False),
            ("is_dismissed", "int64", False),
            ("is_not_out", "int64", False),
            ("dismissal_kind", "string", False),
        ]),
        ("fact_player_match_bowling", "fact_player_match_bowling.csv", [
            ("match_id", "int64", False),
            ("innings_no", "int64", False),
            ("bowler_id", "int64", False),
            ("season_id", "int64", False),
            ("bowling_team_id", "int64", False),
            ("opponent_team_id", "int64", False),
            ("legal_balls", "int64", False),
            ("runs_conceded", "int64", False),
            ("wickets_taken", "int64", False),
            ("dot_balls_bowled", "int64", False),
            ("wides_count", "int64", False),
            ("noballs_count", "int64", False),
            ("is_3w_haul", "int64", False),
            ("is_4w_haul", "int64", False),
            ("is_5w_haul", "int64", False),
        ]),
        ("fact_deliveries", "fact_deliveries.csv", [
            ("delivery_id", "int64", False),
            ("match_id", "int64", False),
            ("season_id", "int64", False),
            ("innings_no", "int64", False),
            ("over_num", "int64", False),
            ("ball_num", "int64", False),
            ("match_phase", "string", False),
            ("batter_id", "int64", False),
            ("bowler_id", "int64", False),
            ("non_striker_id", "int64", False),
            ("batting_team_id", "int64", False),
            ("bowling_team_id", "int64", False),
            ("extra_type", "string", False),
            ("batsman_run", "int64", False),
            ("extras_run", "int64", False),
            ("total_run", "int64", False),
            ("bowler_conceded_run", "int64", False),
            ("is_legal_bat_ball", "int64", False),
            ("is_legal_bowl_ball", "int64", False),
            ("is_wide", "int64", False),
            ("is_noball", "int64", False),
            ("is_four", "int64", False),
            ("is_six", "int64", False),
            ("is_batter_dismissed", "int64", False),
            ("is_bowler_wicket", "int64", False),
            ("is_super_over", "int64", False),
            ("player_out_id", "int64", True),
            ("dismissal_kind", "string", False),
        ]),
    ]

    tables = [build_table(tname, csv, cols) for tname, csv, cols in table_specs]

    # Disconnected Player Comparison Slicer Tables
    for cmp_table in ("dim_player_compare_a", "dim_player_compare_b"):
        tables.append({
            "name": cmp_table,
            "columns": [
                {
                    "name": "player_name",
                    "dataType": "string",
                    "sourceColumn": "dim_player[player_name]",
                    "isDataTypeInferred": True,
                }
            ],
            "partitions": [
                {
                    "name": f"{cmp_table}_partition",
                    "mode": "import",
                    "source": {
                        "type": "calculated",
                        "expression": "DISTINCT('dim_player'[player_name])",
                    },
                }
            ],
        })

    # Dedicated _Measures table
    formatted_measures = []
    for m in measures:
        fmt_str = "#,0"
        name_lower = m["name"].lower()
        if any(k in name_lower for k in ("avg", "average", "rate", "economy", "display", "%")):
            fmt_str = "0.00"
        if "highest score display" in name_lower:
            fmt_str = "@"
        formatted_measures.append({
            "name": m["name"],
            "expression": m["expression"],
            "formatString": fmt_str,
        })

    tables.append({
        "name": "_Measures",
        "columns": [
            {
                "name": "Value",
                "dataType": "int64",
                "isHidden": True,
                "sourceColumn": "Value",
                "summarizeBy": "none",
            }
        ],
        "measures": formatted_measures,
        "partitions": [
            {
                "name": "_Measures_partition",
                "mode": "import",
                "source": {
                    "type": "calculated",
                    "expression": "DATATABLE(\"Value\", INTEGER, {{1}})",
                },
            }
        ],
    })

    rel_specs = [
        ("dim_match", "season_id", "dim_season", "season_id"),
        ("dim_match", "venue_id", "dim_venue", "venue_id"),
        ("fact_player_match_batting", "match_id", "dim_match", "match_id"),
        ("fact_player_match_bowling", "match_id", "dim_match", "match_id"),
        ("fact_deliveries", "match_id", "dim_match", "match_id"),
        ("fact_player_match_batting", "batter_id", "dim_player", "player_id"),
        ("fact_player_match_bowling", "bowler_id", "dim_player", "player_id"),
        ("fact_player_match_batting", "batting_team_id", "dim_team", "team_id"),
        ("fact_player_match_bowling", "bowling_team_id", "dim_team", "team_id"),
    ]
    relationships = [
        {
            "name": str(uuid.uuid4()),
            "fromTable": ft,
            "fromColumn": fc,
            "toTable": tt,
            "toColumn": tc,
        }
        for ft, fc, tt, tc in rel_specs
    ]

    return {
        "compatibilityLevel": 1567,
        "model": {
            "culture": "en-US",
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "tables": tables,
            "relationships": relationships,
        },
    }


def make_col_select(entity: str, prop: str, alias: str = "t") -> dict:
    return {
        "Column": {
            "Expression": {"SourceRef": {"Source": alias}},
            "Property": prop,
        },
        "Name": f"{entity}.{prop}",
        "NativeReferenceName": prop,
    }


def make_meas_select(entity: str, prop: str, alias: str = "m") -> dict:
    return {
        "Measure": {
            "Expression": {"SourceRef": {"Source": alias}},
            "Property": prop,
        },
        "Name": f"{entity}.{prop}",
        "NativeReferenceName": prop,
    }


def make_vc(x: float, y: float, w: float, h: float, z: int, tab: int, visual_type: str,
            projections: dict, from_list: list, select_list: list, title: str = "") -> dict:
    vid = uuid.uuid4().hex[:20]
    single_visual = {
        "visualType": visual_type,
        "projections": projections,
        "prototypeQuery": {
            "Version": 2,
            "From": from_list,
            "Select": select_list,
        },
        "drillFilterOtherVisuals": True,
    }
    if title:
        single_visual["vcObjects"] = {
            "title": [
                {
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "text": {"expr": {"Literal": {"Value": f"'{title}'"}}},
                    }
                }
            ]
        }
    cfg = {
        "name": vid,
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": tab}}],
        "singleVisual": single_visual,
    }
    return {
        "x": x,
        "y": y,
        "z": z,
        "width": w,
        "height": h,
        "tabOrder": tab,
        "config": json.dumps(cfg, separators=(",", ":")),
        "filters": "[]",
    }


def make_slicer(x: float, y: float, w: float, h: float, z: int, tab: int, entity: str, col: str, title: str) -> dict:
    return make_vc(
        x, y, w, h, z, tab,
        "slicer",
        {"Values": [{"queryRef": f"{entity}.{col}", "active": True}]},
        [{"Name": "s", "Entity": entity, "Type": 0}],
        [make_col_select(entity, col, "s")],
        title=title,
    )


def make_card(x: float, y: float, w: float, h: float, z: int, tab: int, measure: str, title: str) -> dict:
    return make_vc(
        x, y, w, h, z, tab,
        "card",
        {"Values": [{"queryRef": f"_Measures.{measure}"}]},
        [{"Name": "m", "Entity": "_Measures", "Type": 0}],
        [make_meas_select("_Measures", measure, "m")],
        title=title,
    )


def build_report_json() -> dict:
    # Page 1: Executive Overview & Top Performers
    p1_visuals = [
        make_slicer(20, 16, 280, 74, 1, 1, "dim_season", "season_year", "Season"),
        make_slicer(316, 16, 290, 74, 2, 2, "dim_season", "era_label", "Era"),
        make_slicer(622, 16, 320, 74, 3, 3, "dim_team", "team_canonical", "Franchise"),
        make_slicer(958, 16, 302, 74, 4, 4, "dim_venue", "city_clean", "City"),
        make_card(20, 104, 236, 108, 5, 5, "Total Matches (Bat)", "Matches"),
        make_card(270, 104, 236, 108, 6, 6, "Total Runs", "Total Runs"),
        make_card(520, 104, 236, 108, 7, 7, "Total Wickets", "Total Wickets"),
        make_card(770, 104, 236, 108, 8, 8, "Batting Strike Rate", "Overall Strike Rate"),
        make_card(1020, 104, 240, 108, 9, 9, "Bowling Economy Rate", "Overall Economy"),
        make_vc(
            20, 226, 610, 474, 10, 10, "tableEx",
            {
                "Values": [
                    {"queryRef": "dim_player.player_name"},
                    {"queryRef": "_Measures.Total Runs"},
                    {"queryRef": "_Measures.Batting Average"},
                    {"queryRef": "_Measures.Batting Strike Rate"},
                    {"queryRef": "_Measures.Batting Runs Rank (Tie-Aware)"},
                ]
            },
            [
                {"Name": "p", "Entity": "dim_player", "Type": 0},
                {"Name": "m", "Entity": "_Measures", "Type": 0},
            ],
            [
                make_col_select("dim_player", "player_name", "p"),
                make_meas_select("_Measures", "Total Runs", "m"),
                make_meas_select("_Measures", "Batting Average", "m"),
                make_meas_select("_Measures", "Batting Strike Rate", "m"),
                make_meas_select("_Measures", "Batting Runs Rank (Tie-Aware)", "m"),
            ],
            title="Orange Cap Leaders (Batting)",
        ),
        make_vc(
            650, 226, 610, 474, 11, 11, "tableEx",
            {
                "Values": [
                    {"queryRef": "dim_player.player_name"},
                    {"queryRef": "_Measures.Total Wickets"},
                    {"queryRef": "_Measures.Bowling Economy Rate"},
                    {"queryRef": "_Measures.Bowling Average"},
                    {"queryRef": "_Measures.Bowling Wickets Rank (Tie-Aware)"},
                ]
            },
            [
                {"Name": "p", "Entity": "dim_player", "Type": 0},
                {"Name": "m", "Entity": "_Measures", "Type": 0},
            ],
            [
                make_col_select("dim_player", "player_name", "p"),
                make_meas_select("_Measures", "Total Wickets", "m"),
                make_meas_select("_Measures", "Bowling Economy Rate", "m"),
                make_meas_select("_Measures", "Bowling Average", "m"),
                make_meas_select("_Measures", "Bowling Wickets Rank (Tie-Aware)", "m"),
            ],
            title="Purple Cap Leaders (Bowling)",
        ),
    ]

    # Page 2: Player Cards & Phases
    p2_visuals = [
        make_slicer(20, 16, 400, 76, 1, 1, "dim_player", "player_name", "Select Player"),
        make_card(440, 16, 260, 76, 2, 2, "Highest Score Display", "Highest Score"),
        make_card(714, 16, 266, 76, 3, 3, "Fifties (50s)", "Fifties (50s)"),
        make_card(994, 16, 266, 76, 4, 4, "Hundreds (100s)", "Hundreds (100s)"),
        make_card(20, 106, 236, 108, 5, 5, "Total Runs", "Career Runs"),
        make_card(270, 106, 236, 108, 6, 6, "Batting Average", "Batting Average"),
        make_card(520, 106, 236, 108, 7, 7, "Batting Strike Rate", "Strike Rate"),
        make_card(770, 106, 236, 108, 8, 8, "Total Wickets", "Career Wickets"),
        make_card(1020, 106, 240, 108, 9, 9, "Bowling Economy Rate", "Economy Rate"),
        make_vc(
            20, 228, 760, 472, 10, 10, "lineClusteredColumnComboChart",
            {
                "Category": [{"queryRef": "dim_season.season_year", "active": True}],
                "Y": [{"queryRef": "_Measures.Total Runs"}],
                "Y2": [{"queryRef": "_Measures.Batting Strike Rate"}],
            },
            [
                {"Name": "s", "Entity": "dim_season", "Type": 0},
                {"Name": "m", "Entity": "_Measures", "Type": 0},
            ],
            [
                make_col_select("dim_season", "season_year", "s"),
                make_meas_select("_Measures", "Total Runs", "m"),
                make_meas_select("_Measures", "Batting Strike Rate", "m"),
            ],
            title="Season-by-Season Trajectory (Runs & Strike Rate)",
        ),
        make_vc(
            796, 228, 464, 472, 11, 11, "clusteredBarChart",
            {
                "Category": [{"queryRef": "fact_deliveries.match_phase", "active": True}],
                "Y": [
                    {"queryRef": "_Measures.Phase Strike Rate"},
                    {"queryRef": "_Measures.Phase Economy Rate"},
                ],
            },
            [
                {"Name": "f", "Entity": "fact_deliveries", "Type": 0},
                {"Name": "m", "Entity": "_Measures", "Type": 0},
            ],
            [
                make_col_select("fact_deliveries", "match_phase", "f"),
                make_meas_select("_Measures", "Phase Strike Rate", "m"),
                make_meas_select("_Measures", "Phase Economy Rate", "m"),
            ],
            title="Match Phase Breakdown (Powerplay / Middle / Death)",
        ),
    ]

    # Page 3: Player Comparison
    p3_visuals = [
        make_slicer(20, 16, 600, 74, 1, 1, "dim_player_compare_a", "player_name", "Player A"),
        make_slicer(660, 16, 600, 74, 2, 2, "dim_player_compare_b", "player_name", "Player B"),
        make_card(20, 104, 194, 106, 3, 3, "Player A Runs", "Player A Runs"),
        make_card(224, 104, 194, 106, 4, 4, "Player A Batting Avg", "Player A Avg"),
        make_card(428, 104, 192, 106, 5, 5, "Player A Strike Rate", "Player A SR"),
        make_card(660, 104, 194, 106, 6, 6, "Player B Runs", "Player B Runs"),
        make_card(864, 104, 194, 106, 7, 7, "Player B Batting Avg", "Player B Avg"),
        make_card(1068, 104, 192, 106, 8, 8, "Player B Strike Rate", "Player B SR"),
        make_card(20, 222, 294, 100, 9, 9, "Player A Wickets", "Player A Wickets"),
        make_card(326, 222, 294, 100, 10, 10, "Player A Economy", "Player A Economy"),
        make_card(660, 222, 294, 100, 11, 11, "Player B Wickets", "Player B Wickets"),
        make_card(966, 222, 294, 100, 12, 12, "Player B Economy", "Player B Economy"),
        make_vc(
            20, 336, 1240, 364, 13, 13, "lineChart",
            {
                "Category": [{"queryRef": "dim_season.season_year", "active": True}],
                "Y": [
                    {"queryRef": "_Measures.Player A Runs"},
                    {"queryRef": "_Measures.Player B Runs"},
                ],
            },
            [
                {"Name": "s", "Entity": "dim_season", "Type": 0},
                {"Name": "m", "Entity": "_Measures", "Type": 0},
            ],
            [
                make_col_select("dim_season", "season_year", "s"),
                make_meas_select("_Measures", "Player A Runs", "m"),
                make_meas_select("_Measures", "Player B Runs", "m"),
            ],
            title="Season-by-Season Runs Overlay (Player A vs Player B)",
        ),
    ]

    # Page 4: Data Quality & Edge-Case Audit
    p4_visuals = [
        make_slicer(20, 16, 300, 74, 1, 1, "dim_season", "season_year", "Season Filter"),
        make_card(340, 16, 220, 74, 2, 2, "Total Not Outs", "Not-Out Innings"),
        make_card(574, 16, 220, 74, 3, 3, "Three Wicket Hauls", "3W Hauls"),
        make_card(808, 16, 220, 74, 4, 4, "Four Wicket Hauls", "4W Hauls"),
        make_card(1042, 16, 218, 74, 5, 5, "Boundary Runs %", "Boundary Runs %"),
        make_vc(
            20, 106, 610, 594, 6, 6, "tableEx",
            {
                "Values": [
                    {"queryRef": "dim_player.player_name"},
                    {"queryRef": "_Measures.Total Innings (Bat)"},
                    {"queryRef": "_Measures.Total Runs"},
                    {"queryRef": "_Measures.Batting Average"},
                    {"queryRef": "_Measures.Batting Strike Rate"},
                    {"queryRef": "_Measures.Batting Runs Rank (Tie-Aware)"},
                ]
            },
            [
                {"Name": "p", "Entity": "dim_player", "Type": 0},
                {"Name": "m", "Entity": "_Measures", "Type": 0},
            ],
            [
                make_col_select("dim_player", "player_name", "p"),
                make_meas_select("_Measures", "Total Innings (Bat)", "m"),
                make_meas_select("_Measures", "Total Runs", "m"),
                make_meas_select("_Measures", "Batting Average", "m"),
                make_meas_select("_Measures", "Batting Strike Rate", "m"),
                make_meas_select("_Measures", "Batting Runs Rank (Tie-Aware)", "m"),
            ],
            title="Batting Verification & Undefeated/Zero-Ball Edge Cases",
        ),
        make_vc(
            650, 106, 610, 594, 7, 7, "tableEx",
            {
                "Values": [
                    {"queryRef": "dim_player.player_name"},
                    {"queryRef": "_Measures.Total Overs Display"},
                    {"queryRef": "_Measures.Total Wickets"},
                    {"queryRef": "_Measures.Bowling Economy Rate"},
                    {"queryRef": "_Measures.Bowling Average"},
                    {"queryRef": "_Measures.Bowling Wickets Rank (Tie-Aware)"},
                ]
            },
            [
                {"Name": "p", "Entity": "dim_player", "Type": 0},
                {"Name": "m", "Entity": "_Measures", "Type": 0},
            ],
            [
                make_col_select("dim_player", "player_name", "p"),
                make_meas_select("_Measures", "Total Overs Display", "m"),
                make_meas_select("_Measures", "Total Wickets", "m"),
                make_meas_select("_Measures", "Bowling Economy Rate", "m"),
                make_meas_select("_Measures", "Bowling Average", "m"),
                make_meas_select("_Measures", "Bowling Wickets Rank (Tie-Aware)", "m"),
            ],
            title="Bowling Verification & Tied-Rank Audit",
        ),
    ]

    sections_spec = [
        ("ReportSectionOverview", "Executive Overview", 0, p1_visuals),
        ("ReportSectionPlayerCards", "Player Cards & Phases", 1, p2_visuals),
        ("ReportSectionCompare", "Player Comparison", 2, p3_visuals),
        ("ReportSectionAudit", "Data Quality & Audit", 3, p4_visuals),
    ]

    sections = []
    for name, disp, ordinal, visuals in sections_spec:
        sections.append({
            "config": "{}",
            "displayName": disp,
            "displayOption": 1,
            "filters": "[]",
            "height": 720,
            "name": name,
            "ordinal": ordinal,
            "visualContainers": visuals,
            "width": 1280,
        })

    report_config = {
        "version": "5.55",
        "themeCollection": {
            "customTheme": {
                "name": "ipl_theme",
                "version": "5.55",
                "type": 2,
            }
        },
        "activeSectionIndex": 0,
        "defaultDrillFilterOtherVisuals": True,
    }

    return {
        "config": json.dumps(report_config, separators=(",", ":")),
        "layoutOptimization": 0,
        "resourcePackages": [
            {
                "name": "RegisteredResources",
                "type": 1,
                "items": [
                    {
                        "name": "ipl_theme",
                        "path": "ipl_theme.json",
                        "type": 202,
                    }
                ],
            }
        ],
        "sections": sections,
    }


def main():
    measures = parse_dax_measures(PBI_DIR / "dax_measures.dax")
    print(f"Parsed {len(measures)} DAX measures from dax_measures.dax")

    # 1. Root .pbip
    pbip_path = PBI_DIR / f"{PROJECT_NAME}.pbip"
    pbip_payload = {
        "version": "1.0",
        "artifacts": [
            {"report": {"path": f"{PROJECT_NAME}.Report"}},
            {"semanticModel": {"path": f"{PROJECT_NAME}.SemanticModel"}},
        ],
        "settings": {"enableAutoRecovery": True},
    }
    pbip_path.write_text(json.dumps(pbip_payload, indent=2), encoding="utf-8")

    # 2. SemanticModel
    sm_dir = PBI_DIR / f"{PROJECT_NAME}.SemanticModel"
    sm_dir.mkdir(parents=True, exist_ok=True)
    (sm_dir / "definition.pbism").write_text(
        json.dumps({"version": "1.0", "settings": {}}, indent=2), encoding="utf-8"
    )
    model_bim = build_model_bim(measures)
    (sm_dir / "model.bim").write_text(json.dumps(model_bim, indent=2), encoding="utf-8")

    # 3. Report
    rep_dir = PBI_DIR / f"{PROJECT_NAME}.Report"
    res_dir = rep_dir / "StaticResources" / "RegisteredResources"
    res_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(PBI_DIR / "ipl_theme.json", res_dir / "ipl_theme.json")

    (rep_dir / "definition.pbir").write_text(
        json.dumps({
            "version": "1.0",
            "datasetReference": {
                "byPath": {"path": f"../{PROJECT_NAME}.SemanticModel"},
                "byConnection": None,
            },
        }, indent=2),
        encoding="utf-8",
    )
    (rep_dir / "report.json").write_text(
        json.dumps(build_report_json(), indent=2), encoding="utf-8"
    )

    print(f"Generated Power BI Project: {pbip_path}")


if __name__ == "__main__":
    main()
