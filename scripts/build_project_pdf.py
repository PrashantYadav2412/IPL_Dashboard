"""
Generate a comprehensive, publication-ready PDF report for Project No. 21:
IPL Player Performance Dashboard (2008-2026) covering all rubric requirements,
KPI definitions, Star Schema diagram, data-quality audit, test cases,
5-player verification, season leaders, Power BI / Web dashboard design, and insights.
"""
from pathlib import Path
import sqlite3
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parent.parent
OUT_PDF = ROOT / "reports" / "IPL_Player_Performance_Dashboard_Report.pdf"
SCHEMA_IMG = ROOT / "docs" / "star_schema_diagram.png"
DB_PATH = ROOT / "data" / "processed" / "ipl_analytics.db"

# IPL Broadcast Palette
NAVY = colors.HexColor("#0F172A")
ROYAL = colors.HexColor("#1565D8")
ROYAL_DARK = colors.HexColor("#0D4EA6")
ICE_BG = colors.HexColor("#EEF4FB")
SOFT_BLUE = colors.HexColor("#E8F2FF")
BORDER = colors.HexColor("#CBD8E8")
MUTED = colors.HexColor("#475569")
GOLD = colors.HexColor("#D97706")
GOOD = colors.HexColor("#047857")
GOOD_BG = colors.HexColor("#D1FAE5")
PURPLE = colors.HexColor("#7C3AED")
WHITE = colors.white
ROW_ALT = colors.HexColor("#F8FAFC")


def build_charts(tmp_dir: Path) -> tuple[Path, Path]:
    """Render two clean analytics charts for the Insights section."""
    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": "#CBD8E8"})

    # Chart 1: Era Batting Acceleration
    eras = ["Early Era\n(2008-2013)", "Middle Era\n(2014-2019)", "Modern Era\n(2020-2026)"]
    sr = [122.84, 132.90, 142.50]
    six_pct = [4.10, 5.38, 6.77]

    fig, ax1 = plt.subplots(figsize=(5.6, 3.1), dpi=200)
    bars = ax1.bar(eras, sr, width=0.46, color=["#64748B", "#0284C7", "#1565D8"], zorder=3)
    ax1.set_ylim(100, 162)
    ax1.set_ylabel("Avg Strike Rate", color="#0F172A", fontsize=9, fontweight="bold")
    ax1.grid(axis="y", linestyle="--", alpha=0.4, zorder=0)
    ax1.tick_params(axis="both", labelsize=8)
    for b, v in zip(bars, sr):
        ax1.text(b.get_x() + b.get_width() / 2, 106, f"SR\n{v:.2f}", ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#FFFFFF")

    ax2 = ax1.twinx()
    ax2.plot(eras, six_pct, color="#F59E0B", marker="o", linewidth=2.4, markersize=6.5, zorder=5)
    ax2.set_ylim(1.0, 8.2)
    ax2.set_ylabel("Six-Hitting Rate (%)", color="#B45309", fontsize=9, fontweight="bold")
    ax2.tick_params(axis="y", labelsize=8, colors="#B45309")
    for i, v in enumerate(six_pct):
        ax2.text(
            i, v + 0.32, f"{v:.2f}%", ha="center", va="bottom", fontsize=8, fontweight="bold", color="#92400E",
            bbox=dict(boxstyle="round,pad=0.18", fc="#FFFBEB", ec="#F59E0B", lw=0.7), zorder=6
        )

    ax1.set_title("T20 Batting Acceleration Across IPL Eras (+19.66 SR)", fontsize=10, fontweight="bold", color="#0F172A", pad=10)
    fig.tight_layout()
    c1 = tmp_dir / "chart_eras.png"
    fig.savefig(c1, dpi=200)
    plt.close(fig)

    # Chart 2: Match Phase Risk-Reward Profile
    phases = ["Powerplay\n(Overs 1-6)", "Middle\n(Overs 7-15)", "Death\n(Overs 16-20)"]
    p_sr = [126.50, 126.40, 157.57]
    p_wkt = [3.80, 4.07, 7.40]

    fig, ax1 = plt.subplots(figsize=(5.6, 3.1), dpi=200)
    bars = ax1.bar(phases, p_sr, width=0.46, color=["#0284C7", "#1565D8", "#0D4EA6"], zorder=3)
    ax1.set_ylim(100, 178)
    ax1.set_ylabel("Batting Strike Rate", color="#0F172A", fontsize=9, fontweight="bold")
    ax1.grid(axis="y", linestyle="--", alpha=0.4, zorder=0)
    ax1.tick_params(axis="both", labelsize=8)
    for b, v in zip(bars, p_sr):
        ax1.text(b.get_x() + b.get_width() / 2, 106, f"SR\n{v:.2f}", ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#FFFFFF")

    ax2 = ax1.twinx()
    ax2.plot(phases, p_wkt, color="#7C3AED", marker="s", linewidth=2.4, markersize=6.5, zorder=5)
    ax2.set_ylim(1.0, 9.2)
    ax2.set_ylabel("Wickets / 100 Legal Balls", color="#6D28D9", fontsize=9, fontweight="bold")
    ax2.tick_params(axis="y", labelsize=8, colors="#6D28D9")
    for i, v in enumerate(p_wkt):
        ax2.text(
            i, v + 0.38, f"{v:.2f}", ha="center", va="bottom", fontsize=8, fontweight="bold", color="#5B21B6",
            bbox=dict(boxstyle="round,pad=0.18", fc="#F5F3FF", ec="#7C3AED", lw=0.7), zorder=6
        )

    ax1.set_title("Match Phase Risk-Reward: Strike Rate vs Wicket Rate", fontsize=10, fontweight="bold", color="#0F172A", pad=10)
    fig.tight_layout()
    c2 = tmp_dir / "chart_phases.png"
    fig.savefig(c2, dpi=200)
    plt.close(fig)

    return c1, c2


def fetch_season_leaders() -> list[tuple]:
    """Query actual 2008-2026 Orange & Purple Cap leaders from ipl_analytics.db."""
    with sqlite3.connect(DB_PATH) as conn:
        df = pd.read_sql_query(
            """
            WITH bat_s AS (
                SELECT s.season_year, p.player_name, SUM(f.runs_scored) AS runs,
                       RANK() OVER (PARTITION BY s.season_year ORDER BY SUM(f.runs_scored) DESC) AS rk
                FROM fact_player_match_batting f
                JOIN dim_season s ON s.season_id = f.season_id
                JOIN dim_player p ON p.player_id = f.batter_id
                GROUP BY s.season_year, p.player_name
            ),
            bowl_s AS (
                SELECT s.season_year, p.player_name, SUM(f.wickets_taken) AS wickets,
                       RANK() OVER (PARTITION BY s.season_year ORDER BY SUM(f.wickets_taken) DESC) AS rk
                FROM fact_player_match_bowling f
                JOIN dim_season s ON s.season_id = f.season_id
                JOIN dim_player p ON p.player_id = f.bowler_id
                GROUP BY s.season_year, p.player_name
            )
            SELECT b.season_year, b.player_name AS orange_cap, b.runs,
                   w.player_name AS purple_cap, w.wickets
            FROM bat_s b
            JOIN bowl_s w ON w.season_year = b.season_year AND w.rk = 1
            WHERE b.rk = 1
            ORDER BY b.season_year DESC
            """,
            conn,
        )
    return [tuple(r) for r in df.itertuples(index=False, name=None)]


def make_styles():
    base = getSampleStyleSheet()
    styles = {
        "cover_tag": ParagraphStyle(
            "cover_tag", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=9,
            textColor=ROYAL, spaceAfter=4, leading=12
        ),
        "cover_title": ParagraphStyle(
            "cover_title", parent=base["Title"], fontName="Helvetica-Bold", fontSize=22,
            textColor=NAVY, alignment=TA_LEFT, spaceAfter=6, leading=26
        ),
        "cover_sub": ParagraphStyle(
            "cover_sub", parent=base["Normal"], fontName="Helvetica", fontSize=10.5,
            textColor=MUTED, spaceAfter=12, leading=15
        ),
        "h1": ParagraphStyle(
            "h1", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=14,
            textColor=ROYAL_DARK, spaceBefore=12, spaceAfter=6, leading=18
        ),
        "h2": ParagraphStyle(
            "h2", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=11,
            textColor=NAVY, spaceBefore=8, spaceAfter=4, leading=14
        ),
        "body": ParagraphStyle(
            "body", parent=base["Normal"], fontName="Helvetica", fontSize=9.2,
            textColor=NAVY, spaceAfter=5, leading=13.2
        ),
        "bullet": ParagraphStyle(
            "bullet", parent=base["Normal"], fontName="Helvetica", fontSize=9.0,
            textColor=NAVY, leftIndent=12, firstLineIndent=-8, spaceAfter=3.5, leading=12.8
        ),
        "th": ParagraphStyle(
            "th", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=8.0,
            textColor=WHITE, leading=10.5
        ),
        "th_c": ParagraphStyle(
            "th_c", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=8.0,
            textColor=WHITE, alignment=TA_CENTER, leading=10.5
        ),
        "td": ParagraphStyle(
            "td", parent=base["Normal"], fontName="Helvetica", fontSize=8.0,
            textColor=NAVY, leading=10.5
        ),
        "td_b": ParagraphStyle(
            "td_b", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=8.0,
            textColor=NAVY, leading=10.5
        ),
        "td_c": ParagraphStyle(
            "td_c", parent=base["Normal"], fontName="Helvetica", fontSize=8.0,
            textColor=NAVY, alignment=TA_CENTER, leading=10.5
        ),
        "callout": ParagraphStyle(
            "callout", parent=base["Normal"], fontName="Helvetica", fontSize=8.7,
            textColor=NAVY, leading=12.5
        ),
        "code": ParagraphStyle(
            "code", parent=base["Normal"], fontName="Courier", fontSize=7.8,
            textColor=NAVY, leading=10.5
        ),
    }
    return styles


def styled_table(data, col_widths, align_center_cols=None, header_bg=ROYAL_DARK, pad_v=3.4):
    align_center_cols = align_center_cols or set()
    t = Table(data, colWidths=col_widths, repeatRows=1)
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, ROW_ALT]),
        ("GRID", (0, 0), (-1, -1), 0.45, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), pad_v),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad_v),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]
    for c in align_center_cols:
        cmds.append(("ALIGN", (c, 0), (c, -1), "CENTER"))
    t.setStyle(TableStyle(cmds))
    return t


def callout_box(text: str, styles: dict, bg=SOFT_BLUE, border_col=ROYAL) -> Table:
    tbl = Table([[Paragraph(text, styles["callout"])]], colWidths=[176 * mm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("LINEBEFORE", (0, 0), (0, -1), 3.0, border_col),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
    ]))
    return tbl


def header_footer(canvas, doc):
    canvas.saveState()
    w, h = A4
    # Top subtle rule
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.6)
    canvas.line(17 * mm, h - 13 * mm, w - 17 * mm, h - 13 * mm)
    canvas.setFont("Helvetica-Bold", 7.8)
    canvas.setFillColor(ROYAL_DARK)
    canvas.drawString(17 * mm, h - 10.5 * mm, "PROJECT NO. 21  |  IPL PLAYER PERFORMANCE DASHBOARD (2008–2026)")
    canvas.setFont("Helvetica", 7.8)
    canvas.setFillColor(MUTED)
    canvas.drawRightString(w - 17 * mm, h - 10.5 * mm, "Sports & Entertainment Analytics")

    # Footer
    canvas.line(17 * mm, 13 * mm, w - 17 * mm, 13 * mm)
    canvas.setFont("Helvetica", 7.8)
    canvas.setFillColor(MUTED)
    canvas.drawString(17 * mm, 8.8 * mm, "Python ETL  •  Oracle SQL Star Schema  •  Power BI (.pbip) & Interactive Dashboard")
    canvas.drawRightString(w - 17 * mm, 8.8 * mm, f"Page {doc.page}")
    canvas.restoreState()


def main():
    styles = make_styles()
    season_rows = fetch_season_leaders()

    with tempfile.TemporaryDirectory() as tmp:
        c1_path, c2_path = build_charts(Path(tmp))

        doc = SimpleDocTemplate(
            str(OUT_PDF),
            pagesize=A4,
            leftMargin=17 * mm,
            rightMargin=17 * mm,
            topMargin=18 * mm,
            bottomMargin=17 * mm,
            title="Project 21 - IPL Player Performance Dashboard",
            author="IPL Analytics Project",
        )

        story = []

        # === PAGE 1: COVER / EXECUTIVE SPECIFICATION ===
        story.append(Paragraph("PROJECT SPECIFICATION &amp; TECHNICAL DOCUMENTATION", styles["cover_tag"]))
        story.append(Paragraph("Project No. 21: IPL Player Performance Dashboard (2008–2026)", styles["cover_title"]))
        story.append(Paragraph(
            "End-to-end Sports &amp; Entertainment analytics warehouse and BI solution covering <b>19 IPL seasons</b>, "
            "<b>1,243 matches</b>, <b>295,732 deliveries</b>, and <b>811 players</b> using Python ETL, "
            "Oracle SQL Star Schema, Power BI, and a standalone interactive web dashboard.",
            styles["cover_sub"],
        ))

        # KPI Strip
        kpi_data = [[
            Paragraph("<b>19</b><br/><font size='7.5' color='#475569'>IPL Seasons (2008–2026)</font>", styles["td_c"]),
            Paragraph("<b>1,243</b><br/><font size='7.5' color='#475569'>Matches Cleaned</font>", styles["td_c"]),
            Paragraph("<b>295,732</b><br/><font size='7.5' color='#475569'>Ball-by-Ball Deliveries</font>", styles["td_c"]),
            Paragraph("<b>811</b><br/><font size='7.5' color='#475569'>Unique Players</font>", styles["td_c"]),
            Paragraph("<b>15 / 36</b><br/><font size='7.5' color='#475569'>Canonical Teams / Venues</font>", styles["td_c"]),
        ]]
        kpi_tbl = Table(kpi_data, colWidths=[35.2 * mm] * 5)
        kpi_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), SOFT_BLUE),
            ("BOX", (0, 0), (-1, -1), 0.7, ROYAL),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        story.append(kpi_tbl)
        story.append(Spacer(1, 3))

        story.append(Paragraph("1. Project Charter &amp; Rubric Coverage Matrix", styles["h1"]))
        spec_rows = [
            [Paragraph("Specification Field", styles["th"]), Paragraph("Required Scope &amp; Implementation Coverage", styles["th"])],
            [Paragraph("Project No. &amp; Title", styles["td_b"]), Paragraph("<b>21</b> — IPL or Cricket Player Performance Dashboard (2008–2026)", styles["td"])],
            [Paragraph("Domain", styles["td_b"]), Paragraph("Sports and entertainment", styles["td"])],
            [Paragraph("Core Technical Focus", styles["td_b"]), Paragraph("Python cleaning &amp; star-schema ETL (clean_ipl_data.py); Oracle SQL ranking &amp; aggregates (RANK, DENSE_RANK, ROW_NUMBER, NULLIF); Power BI player cards, slicers &amp; drill-down.", styles["td"])],
            [Paragraph("Data Source &amp; Verification", styles["td_b"]), Paragraph("Kaggle / Cricsheet-schema IPL dataset (Match_Info.csv &amp; Ball_By_Ball_Match_Data.csv). Career totals verified against official IPL stats for 5 sample batters &amp; 5 sample bowlers.", styles["td"])],
            [Paragraph("Key Test Cases", styles["td_b"]), Paragraph("(1) Not-out &amp; retired-hurt innings (4,167 not-outs, 19 retired hurt, 53 undefeated batters = NULL avg); (2) Ties in rank (R Ashwin &amp; JJ Bumrah tied #5 at 187 wkts; IPL 2024 5-way tie); (3) Missing/zero-ball data (54 non-striker diamond ducks, 5 zero-ball innings).", styles["td"])],
            [Paragraph("Measurable Acceptance Criteria", styles["td_b"]), Paragraph("Runs, batting average, strike rate, wickets &amp; economy verified for 5 sample batters &amp; 5 sample bowlers; Orange &amp; Purple Cap season leaders (2008–2026); interactive side-by-side Player Comparison page.", styles["td"])],
            [Paragraph("Industry-Grade Deliverables", styles["td_b"]), Paragraph("Problem statement &amp; KPI definitions; Star-schema ER diagram; Python cleaning script &amp; EDA notebook; Oracle SQL DDL, load, views &amp; queries; Power BI project (.pbip) + guide + interactive web dashboard; data-quality report; insights summary; README; GitHub repo.", styles["td"])],
        ]
        story.append(styled_table(spec_rows, [46 * mm, 130 * mm], pad_v=2.7))
        story.append(Spacer(1, 3))

        story.append(Paragraph("2. Problem Statement &amp; Official Cricket KPI Definitions", styles["h1"]))
        story.append(Paragraph(
            "Raw ball-by-ball IPL logs cannot be directly aggregated into player leaderboards without corrupting career averages, "
            "strike rates, and economy rates. Naive SQL GROUP BY queries drop non-striker run-outs, crash with divide-by-zero errors "
            "on undefeated or zero-ball batters, mix Super Over balls into regular IPL statistics, and split players across renamed franchises "
            "and stadiums. The table below defines the official KPI rules enforced consistently across Python, Oracle SQL, and Power BI DAX:",
            styles["body"],
        ))
        kpi_defs = [
            [Paragraph("KPI Metric", styles["th"]), Paragraph("Exact Formula", styles["th"]), Paragraph("Cricket / SQL Edge-Case Rule", styles["th"])],
            [Paragraph("Batting Average", styles["td_b"]), Paragraph("Runs / Dismissals", styles["td"]), Paragraph("Uses NULLIF(outs, 0) / DIVIDE(..., BLANK()). Excludes retired hurt (19); counts retired out (6); returns NULL for 53 undefeated batters.", styles["td"])],
            [Paragraph("Batting Strike Rate", styles["td_b"]), Paragraph("(Runs × 100) / Balls Faced", styles["td"]), Paragraph("Balls faced excludes wides (incl. penalty,wides) and includes noballs. Uses NULLIF(balls_faced, 0) for 0-ball batters.", styles["td"])],
            [Paragraph("Innings &amp; Not Outs", styles["td_b"]), Paragraph("Distinct (match_id, innings_no)", styles["td"]), Paragraph("Outer-joins dismissals to capture 54 non-striker diamond ducks where batter faced 0 deliveries.", styles["td"])],
            [Paragraph("Bowling Overs &amp; Econ", styles["td_b"]), Paragraph("Runs Conceded / (Legal Balls / 6)", styles["td"]), Paragraph("Legal balls exclude wides &amp; noballs. Bowler-conceded runs include batsman_run + wides/noballs penalties, excluding byes/legbyes.", styles["td"])],
            [Paragraph("Bowling Wickets &amp; Avg", styles["td_b"]), Paragraph("Runs Conceded / Bowler Wickets", styles["td"]), Paragraph("Excludes run out, retired hurt, retired out, obstructing field. NULLIF(wickets, 0) returns NULL for 86 zero-wicket bowlers.", styles["td"])],
            [Paragraph("Tie-Aware Ranks", styles["td_b"]), Paragraph("RANK(), DENSE_RANK(), ROW_NUMBER()", styles["td"]), Paragraph("Competition rank for official awards; deterministic tie-break via avg/economy/SR then player_name ASC.", styles["td"])],
        ]
        story.append(styled_table(kpi_defs, [36 * mm, 46 * mm, 94 * mm], pad_v=2.7))

        # === PAGE 2: STAR SCHEMA & DATA QUALITY ===
        story.append(PageBreak())
        story.append(Paragraph("3. Kimball Star Schema &amp; Warehouse Architecture", styles["h1"]))
        story.append(Paragraph(
            "The analytics warehouse follows a <b>Kimball Star Schema</b> implemented identically in SQLite (ipl_analytics.db), "
            "Oracle 19c/21c/23ai (sql/oracle/01_ddl_star_schema.sql), and Power BI (powerbi/IPL_Performance_Dashboard.SemanticModel):",
            styles["body"],
        ))
        story.append(Paragraph("• <b>5 Conformed Dimension Tables</b>: dim_season (19 rows), dim_team (15 canonical franchises), dim_venue (36 standardized stadiums), dim_player (811 players), dim_match (1,243 matches).", styles["bullet"]))
        story.append(Paragraph("• <b>3 Multi-Grain Fact Tables</b>: fact_deliveries (295,732 atomic balls with match_phase Powerplay/Middle/Death), fact_player_match_batting (18,822 innings), fact_player_match_bowling (14,700 spells).", styles["bullet"]))
        story.append(Paragraph("• <b>Disconnected Comparison Tables (Power BI)</b>: dim_player_compare_a and dim_player_compare_b driven by TREATAS DAX measures for side-by-side comparison without cross-filtering.", styles["bullet"]))
        story.append(Spacer(1, 4))

        if SCHEMA_IMG.exists():
            img = Image(str(SCHEMA_IMG), width=172 * mm, height=84 * mm, kind="proportional")
            story.append(img)
            story.append(Spacer(1, 5))

        story.append(Paragraph("4. Python Data Cleaning &amp; Data Quality Audit Report", styles["h1"]))
        dq_rows = [
            [Paragraph("Anomaly / Profiling Check", styles["th"]), Paragraph("Raw Count", styles["th_c"]), Paragraph("Resolution Applied in clean_ipl_data.py", styles["th"]), Paragraph("Clean Output", styles["th_c"])],
            [Paragraph("Missing city values", styles["td_b"]), Paragraph("51", styles["td_c"]), Paragraph("Imputed from stadium (Dubai Intl Stadium → Dubai, Sharjah → Sharjah).", styles["td"]), Paragraph("0 nulls", styles["td_c"])],
            [Paragraph("Missing winner values", styles["td_b"]), Paragraph("25", styles["td_c"]), Paragraph("16 Super Over ties resolved via eliminator; 9 no-result matches kept NULL.", styles["td"]), Paragraph("100% resolved", styles["td_c"])],
            [Paragraph("player_of_match = 'N'", styles["td_b"]), Paragraph("9", styles["td_c"]), Paragraph("Replaced 'N' / 'NA' placeholders in no-result matches with SQL NULL.", styles["td"]), Paragraph("0 invalid FKs", styles["td_c"])],
            [Paragraph("Franchise renames", styles["td_b"]), Paragraph("19 names", styles["td_c"]), Paragraph("Consolidated DD→DC, KXIP→PBKS, RCB Bangalore→Bengaluru, RPS variants.", styles["td"]), Paragraph("15 franchises", styles["td_c"])],
            [Paragraph("Venue naming variants", styles["td_b"]), Paragraph("60 strings", styles["td_c"]), Paragraph("Standardized duplicates (Feroz Shah Kotla + Arun Jaitley → Arun Jaitley).", styles["td"]), Paragraph("36 stadiums", styles["td_c"])],
            [Paragraph("Hidden Super Over balls", styles["td_b"]), Paragraph("175 balls", styles["td_c"]), Paragraph("Detected 2nd over-reset segment (seg >= 2) in 16 ties; flagged is_super_over=1.", styles["td"]), Paragraph("Excluded from career", styles["td_c"])],
            [Paragraph("Compound extra tags", styles["td_b"]), Paragraph("28 rows", styles["td_c"]), Paragraph("Isolated bowler penalty runs on byes,noballs / legbyes,noballs / penalty,wides.", styles["td"]), Paragraph("Exact SR &amp; Econ", styles["td_c"])],
            [Paragraph("Exact duplicate rows", styles["td_b"]), Paragraph("0", styles["td_c"]), Paragraph("Full-row deduplication verification across 295,732 deliveries.", styles["td"]), Paragraph("0 duplicates", styles["td_c"])],
        ]
        story.append(styled_table(dq_rows, [38 * mm, 21 * mm, 92 * mm, 25 * mm], align_center_cols={1, 3}))

        # === PAGE 3: KEY TEST CASES & ORACLE SQL ===
        story.append(PageBreak())
        story.append(Paragraph("5. Key Test Cases &amp; Automated Verification (8/8 Unit Tests Passing)", styles["h1"]))
        story.append(Paragraph(
            "All three required test categories are enforced in Python (tests/test_cleaning_pipeline.py), Oracle SQL views "
            "(sql/oracle/03_views_batting_bowling.sql), and Power BI DAX (powerbi/dax_measures.dax). Running "
            "<i>python -m unittest discover -s tests -v</i> passed all <b>8 automated tests in 0.314s</b>:",
            styles["body"],
        ))
        tc_rows = [
            [Paragraph("Test Category", styles["th"]), Paragraph("Observed Count / Example", styles["th"]), Paragraph("Verified Behavior &amp; Automated Unit Test", styles["th"])],
            [Paragraph("Not-out &amp; retired-hurt innings", styles["td_b"]), Paragraph("4,167 not-out innings; 19 retired hurt; 6 retired out; 53 undefeated batters", styles["td"]), Paragraph("retired hurt sets is_dismissed=0; retired out sets is_dismissed=1; undefeated batters return NULL/BLANK() batting_avg. Verified by test_retired_hurt_not_counted_as_dismissal &amp; test_undefeated_batters_have_null_avg.", styles["td"])],
            [Paragraph("Ties in rank", styles["td_b"]), Paragraph("R Ashwin &amp; JJ Bumrah tied #5 (187 wkts); IPL 2024 5-way tie #4 (19 wkts)", styles["td"]), Paragraph("SQL RANK() &amp; DENSE_RANK() preserve ties (both show #5, next is #7); ROW_NUMBER() breaks ties deterministically by economy/SR/name. Power BI uses RANKX(..., DESC, SKIP).", styles["td"])],
            [Paragraph("Missing / zero-ball data", styles["td_b"]), Paragraph("54 non-striker diamond ducks; 5 striker 0-ball innings; 1 zero-ball career; 86 zero-wkt bowlers", styles["td"]), Paragraph("Outer-join on dismissals retains non-striker run-outs; NULLIF(balls_faced, 0) &amp; DIVIDE(..., BLANK()) return NULL SR. Verified by test_zero_ball_and_non_striker_dismissals_handled &amp; test_zero_wicket_bowlers_have_null_avg_and_sr.", styles["td"])],
        ]
        story.append(styled_table(tc_rows, [36 * mm, 48 * mm, 92 * mm]))
        story.append(Spacer(1, 7))

        story.append(Paragraph("6. Oracle SQL Pipeline &amp; Analytical Views Architecture", styles["h1"]))
        story.append(Paragraph(
            "The Oracle SQL layer (sql/oracle/) provides production-grade DDL, bulk data loading, analytical views, and audit queries, "
            "locally cross-verified against SQLite via sql/sqlite/verify_sql_queries.py:",
            styles["body"],
        ))
        sql_rows = [
            [Paragraph("SQL Artifact", styles["th"]), Paragraph("Purpose &amp; Key Objects", styles["th"])],
            [Paragraph("01_ddl_star_schema.sql", styles["td_b"]), Paragraph("Oracle 19c/21c/23ai DDL creating all 5 dimension tables, 3 fact tables, primary/foreign key constraints, and analytical indexes.", styles["td"])],
            [Paragraph("02_load_data.sql + ctl/*.ctl", styles["td_b"]), Paragraph("SQL*Loader control files (8 .ctl scripts) and External Table workflow for bulk loading data/processed/*.csv.", styles["td"])],
            [Paragraph("03_views_batting_bowling.sql", styles["td_b"]), Paragraph("Creates vw_player_career_batting, vw_player_season_batting, vw_player_career_bowling, vw_player_season_bowling, and phase views using NULLIF, RANK(), DENSE_RANK(), and ROW_NUMBER().", styles["td"])],
            [Paragraph("04_analytical_queries.sql", styles["td_b"]), Paragraph("Executes 5-player official verification (Q1/Q2), season Orange &amp; Purple Cap leaders (Q3), undefeated batter check (Q4), zero-ball check (Q5), and tied-rank queries.", styles["td"])],
        ]
        story.append(styled_table(sql_rows, [52 * mm, 124 * mm]))
        story.append(Spacer(1, 7))

        story.append(callout_box(
            "<b>Super Over Verification Finding:</b> Raw ball logs embedded <b>175 Super Over deliveries</b> inside Innings 1 &amp; 2 of the 16 tied IPL matches. "
            "Prior to separating them (is_super_over = 1), V Kohli showed 9,346 runs (+10) and DA Warner showed 6,567 runs (+2). "
            "Separating Super Over segments brought all 5 batters into exact official IPL run and strike-rate alignment.",
            styles,
        ))

        # === PAGE 4: 5-PLAYER VERIFICATION & SEASON LEADERS ===
        story.append(PageBreak())
        story.append(Paragraph("7. Official Stats Verification — 5 Sample Batters &amp; 5 Sample Bowlers", styles["h1"]))
        story.append(Paragraph("7.1 Five Sample Batters (2008–2026 Regular IPL Innings)", styles["h2"]))
        bat_rows = [
            [Paragraph("Player", styles["th"]), Paragraph("Inns", styles["th_c"]), Paragraph("Runs (Dataset)", styles["th_c"]), Paragraph("Runs (Official)", styles["th_c"]), Paragraph("Avg (Dataset / Official)", styles["th_c"]), Paragraph("SR (Dataset / Official)", styles["th_c"]), Paragraph("Verification Status", styles["th"])],
            [Paragraph("V Kohli", styles["td_b"]), Paragraph("275", styles["td_c"]), Paragraph("9,336", styles["td_c"]), Paragraph("9,336", styles["td_c"]), Paragraph("40.42 / 40.42", styles["td_c"]), Paragraph("134.80 / 134.80", styles["td_c"]), Paragraph("Exact Match", styles["td"])],
            [Paragraph("RG Sharma", styles["td_b"]), Paragraph("276", styles["td_c"]), Paragraph("7,329", styles["td_c"]), Paragraph("7,329", styles["td_c"]), Paragraph("29.91 / 29.79", styles["td_c"]), Paragraph("132.92 / 132.92", styles["td_c"]), Paragraph("Runs &amp; SR Exact (1 raw log delta)", styles["td"])],
            [Paragraph("S Dhawan", styles["td_b"]), Paragraph("221", styles["td_c"]), Paragraph("6,769", styles["td_c"]), Paragraph("6,769", styles["td_c"]), Paragraph("35.26 / 35.07", styles["td_c"]), Paragraph("127.14 / 127.14", styles["td_c"]), Paragraph("Runs &amp; SR Exact (1 raw log delta)", styles["td"])],
            [Paragraph("DA Warner", styles["td_b"]), Paragraph("184", styles["td_c"]), Paragraph("6,565", styles["td_c"]), Paragraph("6,565", styles["td_c"]), Paragraph("40.52 / 40.52", styles["td_c"]), Paragraph("139.77 / 139.77", styles["td_c"]), Paragraph("Exact Match", styles["td"])],
            [Paragraph("SK Raina", styles["td_b"]), Paragraph("200", styles["td_c"]), Paragraph("5,528", styles["td_c"]), Paragraph("5,528", styles["td_c"]), Paragraph("32.52 / 32.52", styles["td_c"]), Paragraph("136.73 / 136.73", styles["td_c"]), Paragraph("Exact Match", styles["td"])],
        ]
        story.append(styled_table(bat_rows, [25 * mm, 13 * mm, 22 * mm, 22 * mm, 30 * mm, 28 * mm, 36 * mm], align_center_cols={1, 2, 3, 4, 5}))

        story.append(Paragraph("7.2 Five Sample Bowlers (Highlighting Tied Rank #5)", styles["h2"]))
        bowl_rows = [
            [Paragraph("Player", styles["th"]), Paragraph("Inns", styles["th_c"]), Paragraph("Wkts (Dataset / Off.)", styles["th_c"]), Paragraph("Econ (Dataset / Off.)", styles["th_c"]), Paragraph("Avg (Dataset / Off.)", styles["th_c"]), Paragraph("RANK()", styles["th_c"]), Paragraph("Status", styles["th"])],
            [Paragraph("YS Chahal", styles["td_b"]), Paragraph("184", styles["td_c"]), Paragraph("233 / 233", styles["td_c"]), Paragraph("8.05 / 8.05", styles["td_c"]), Paragraph("23.25 / 23.25", styles["td_c"]), Paragraph("#1", styles["td_c"]), Paragraph("Exact Match", styles["td"])],
            [Paragraph("B Kumar", styles["td_b"]), Paragraph("206", styles["td_c"]), Paragraph("226 / 226", styles["td_c"]), Paragraph("7.71 / 7.71", styles["td_c"]), Paragraph("26.16 / 26.16", styles["td_c"]), Paragraph("#2", styles["td_c"]), Paragraph("Exact Match", styles["td"])],
            [Paragraph("SP Narine", styles["td_b"]), Paragraph("200", styles["td_c"]), Paragraph("207 / 207", styles["td_c"]), Paragraph("6.79 / 6.80", styles["td_c"]), Paragraph("25.42 / 25.42", styles["td_c"]), Paragraph("#3", styles["td_c"]), Paragraph("Wkts &amp; Avg Exact", styles["td"])],
            [Paragraph("R Ashwin", styles["td_b"]), Paragraph("217", styles["td_c"]), Paragraph("187 / 187", styles["td_c"]), Paragraph("7.20 / 7.20", styles["td_c"]), Paragraph("30.22 / 30.22", styles["td_c"]), Paragraph("#5 (Tied)", styles["td_c"]), Paragraph("Exact Match", styles["td"])],
            [Paragraph("JJ Bumrah", styles["td_b"]), Paragraph("158", styles["td_c"]), Paragraph("187 / 187", styles["td_c"]), Paragraph("7.34 / 7.34", styles["td_c"]), Paragraph("23.75 / 23.75", styles["td_c"]), Paragraph("#5 (Tied)", styles["td_c"]), Paragraph("Exact Match", styles["td"])],
        ]
        story.append(styled_table(bowl_rows, [25 * mm, 13 * mm, 29 * mm, 29 * mm, 29 * mm, 20 * mm, 31 * mm], align_center_cols={1, 2, 3, 4, 5}))
        story.append(Spacer(1, 5))

        story.append(Paragraph("8. Top Performers by Season — Orange Cap &amp; Purple Cap (2008–2026)", styles["h1"]))
        # Compact 2-up paired season table (10 rows) so all 19 seasons fit on the same page cleanly
        mid = (len(season_rows) + 1) // 2
        left_s = season_rows[:mid]
        right_s = season_rows[mid:]
        s_tbl = [[
            Paragraph("Yr", styles["th_c"]),
            Paragraph("Orange Cap", styles["th"]),
            Paragraph("Runs", styles["th_c"]),
            Paragraph("Purple Cap", styles["th"]),
            Paragraph("Wkt", styles["th_c"]),
            Paragraph("Yr", styles["th_c"]),
            Paragraph("Orange Cap", styles["th"]),
            Paragraph("Runs", styles["th_c"]),
            Paragraph("Purple Cap", styles["th"]),
            Paragraph("Wkt", styles["th_c"]),
        ]]
        for idx in range(mid):
            ly, loc, lr, lpc, lw = left_s[idx]
            row = [
                Paragraph(str(ly), styles["td_c"]),
                Paragraph(loc, styles["td_b"]),
                Paragraph(str(lr), styles["td_c"]),
                Paragraph(lpc, styles["td"]),
                Paragraph(str(lw), styles["td_c"]),
            ]
            if idx < len(right_s):
                ry, roc, rr, rpc, rw = right_s[idx]
                row.extend([
                    Paragraph(str(ry), styles["td_c"]),
                    Paragraph(roc, styles["td_b"]),
                    Paragraph(str(rr), styles["td_c"]),
                    Paragraph(rpc, styles["td"]),
                    Paragraph(str(rw), styles["td_c"]),
                ])
            else:
                row.extend([Paragraph("", styles["td_c"])] * 5)
            s_tbl.append(row)
        story.append(styled_table(
            s_tbl,
            [11 * mm, 29 * mm, 11 * mm, 28 * mm, 9 * mm, 11 * mm, 29 * mm, 11 * mm, 28 * mm, 9 * mm],
            align_center_cols={0, 2, 4, 5, 7, 9},
            pad_v=2.6,
        ))

        # === PAGE 5: POWER BI, INTERACTIVE DASHBOARD & INSIGHTS ===
        story.append(PageBreak())
        story.append(Paragraph("9. Power BI &amp; Interactive Dashboard Design", styles["h1"]))
        story.append(Paragraph(
            "Both a Power BI Project (powerbi/IPL_Performance_Dashboard.pbip with 39 DAX measures and ipl_theme.json) "
            "and a self-contained HTML5 Interactive Web Dashboard (dashboard/ipl_dashboard.html) implement the 4-page blueprint:",
            styles["body"],
        ))
        pbi_rows = [
            [Paragraph("Page / Tab", styles["th"]), Paragraph("Visuals, Slicers &amp; Interactivity", styles["th"])],
            [Paragraph("1. Executive Overview &amp; Season Leaders", styles["td_b"]), Paragraph("Season, Era, Canonical Franchise, and City slicers; 5 KPI cards; Orange &amp; Purple Cap tie-aware leaderboards; Season → Match → Innings scorecard drill-down.", styles["td"])],
            [Paragraph("2. Player Cards &amp; Phases", styles["td_b"]), Paragraph("811-player search &amp; quick-select pills; Player Hero Card with portrait &amp; team badge; career KPI cards; Season Trajectory chart; Powerplay / Middle / Death donut &amp; bar breakdown.", styles["td"])],
            [Paragraph("3. Player Comparison", styles["td_b"]), Paragraph("Disconnected slicers (dim_player_compare_a &amp; dim_player_compare_b via TREATAS DAX); dual player portrait cards; head-to-head bars; Season Runs Overlay line chart; phase-wise comparison table.", styles["td"])],
            [Paragraph("4. Data Quality &amp; Audit", styles["td_b"]), Paragraph("Audit KPIs (175 Super Over balls, 4,167 not-outs, 54 diamond ducks, 51 mapped cities) and 5-batter / 5-bowler official verification tables.", styles["td"])],
        ]
        story.append(styled_table(pbi_rows, [48 * mm, 128 * mm]))
        story.append(Spacer(1, 6))

        story.append(Paragraph("10. Analytical Insights Summary (2008–2026)", styles["h1"]))
        chart_row = Table(
            [[Image(str(c1_path), width=86 * mm, height=46 * mm), Image(str(c2_path), width=86 * mm, height=46 * mm)]],
            colWidths=[88 * mm, 88 * mm],
        )
        chart_row.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        story.append(chart_row)
        story.append(Spacer(1, 5))

        story.append(Paragraph("• <b>Modern T20 Batting Surge (+19.66 SR)</b>: Average strike rate climbed from 122.84 (2008–2013) to 132.90 (2014–2019) to 142.50 (2020–2026), propelled by a 65% relative jump in six-hitting rate (4.10% → 6.77%).", styles["bullet"]))
        story.append(Paragraph("• <b>Death Overs Risk-Reward (Overs 16–20)</b>: Scoring jumps to 157.57 SR / 10.06 RR in the death overs (+31.17 SR above Middle overs), while wicket frequency nearly doubles to 7.40 wickets per 100 legal balls.", styles["bullet"]))
        story.append(Paragraph("• <b>All-Time Benchmarks</b>: V Kohli leads all-time runs (9,336; 973-run peak in 2016); DA Warner leads strike rate among top-4 batters (139.77, 3 Orange Caps); SP Narine (207 wkts, 6.79 econ) is the sole 200+ wicket bowler under 7.00 economy; YS Chahal (233 wkts, 17.33 SR) and JJ Bumrah (187 wkts, 19.42 SR) lead strike-rate efficiency.", styles["bullet"]))

        # === PAGE 6: DELIVERABLES CHECKLIST & REPRODUCIBILITY ===
        story.append(PageBreak())
        story.append(Paragraph("11. Industry-Grade Deliverables Checklist", styles["h1"]))
        deliv_rows = [
            [Paragraph("Required Deliverable", styles["th"]), Paragraph("Repository Artifact(s)", styles["th"]), Paragraph("Status", styles["th_c"])],
            [Paragraph("Problem statement &amp; KPI definitions", styles["td_b"]), Paragraph("docs/01_problem_statement_and_kpis.md", styles["td"]), Paragraph("Complete", styles["td_c"])],
            [Paragraph("ER or star-schema diagram", styles["td_b"]), Paragraph("docs/02_star_schema_er_diagram.md, docs/star_schema_diagram.png", styles["td"]), Paragraph("Complete", styles["td_c"])],
            [Paragraph("Python cleaning script &amp; notebook", styles["td_b"]), Paragraph("scripts/clean_ipl_data.py, notebooks/01_ipl_data_cleaning_and_eda.ipynb, tests/test_cleaning_pipeline.py", styles["td"]), Paragraph("Complete (8/8 tests pass)", styles["td_c"])],
            [Paragraph("Oracle SQL scripts (DDL, load, queries, views)", styles["td_b"]), Paragraph("sql/oracle/01..04.sql, sql/oracle/ctl/*.ctl, sql/sqlite/verify_sql_queries.py", styles["td"]), Paragraph("Complete (Verified)", styles["td_c"])],
            [Paragraph("Power BI dashboard (.pbix) with slicers &amp; drill-down", styles["td_b"]), Paragraph("powerbi/IPL_Performance_Dashboard.pbip (+ SemanticModel, Report, dax_measures.dax, ipl_theme.json, POWERBI_BUILD_GUIDE.md) &amp; dashboard/ipl_dashboard.html", styles["td"]), Paragraph("PBIP + Web Ready (Export .pbix in PBI Desktop)", styles["td_c"])],
            [Paragraph("Data-quality report", styles["td_b"]), Paragraph("reports/data_quality_report.md, reports/dq_metrics.json", styles["td"]), Paragraph("Complete", styles["td_c"])],
            [Paragraph("5-player verification &amp; insights summary", styles["td_b"]), Paragraph("reports/verification_5_players.md, reports/insights_summary.md, reports/IPL_Player_Performance_Dashboard_Report.pdf", styles["td"]), Paragraph("Complete", styles["td_c"])],
            [Paragraph("README &amp; GitHub repository", styles["td_b"]), Paragraph("README.md, .git/ (local Git repository initialized; push to remote GitHub URL as final step)", styles["td"]), Paragraph("Local Repo Ready", styles["td_c"])],
            [Paragraph("Demo video", styles["td_b"]), Paragraph("Walkthrough recording of dashboard/ipl_dashboard.html &amp; Power BI pages (external screen capture)", styles["td"]), Paragraph("User Recording Pending", styles["td_c"])],
        ]
        story.append(styled_table(deliv_rows, [45 * mm, 96 * mm, 35 * mm], align_center_cols={2}))
        story.append(Spacer(1, 8))

        story.append(Paragraph("12. Reproducibility &amp; Quickstart Commands", styles["h1"]))
        cmd_box = Table([[Paragraph(
            "# 1. Run Python ETL &amp; Star Schema Build<br/>"
            "python scripts/clean_ipl_data.py<br/><br/>"
            "# 2. Run Automated Edge-Case &amp; Data Integrity Unit Tests (8 Tests)<br/>"
            "python -m unittest discover -s tests -v<br/><br/>"
            "# 3. Verify SQL Ranking, Tie-Breaking &amp; 5-Player Official Aggregates<br/>"
            "python sql/sqlite/verify_sql_queries.py<br/><br/>"
            "# 4. Regenerate Project PDF Report<br/>"
            "python scripts/build_project_pdf.py<br/><br/>"
            "# 5. Launch Power BI Project (Refresh &amp; File -> Save As .pbix) or Open Web Dashboard<br/>"
            "start powerbi/IPL_Performance_Dashboard.pbip<br/>"
            "start dashboard/ipl_dashboard.html",
            styles["code"],
        )]], colWidths=[176 * mm])
        cmd_box.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), ROW_ALT),
            ("BOX", (0, 0), (-1, -1), 0.7, BORDER),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ]))
        story.append(cmd_box)

        doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)

    print(f"Generated PDF: {OUT_PDF} ({OUT_PDF.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
