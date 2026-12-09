"""Generate a clean Star Schema / ER diagram PNG for docs/star_schema_diagram.png."""
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch


def draw_table(ax, x, y, w, h, title, cols, header_color="#1B365D", body_color="#F8FAFC"):
    # Body box
    body = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.06",
        facecolor=body_color, edgecolor="#475569", linewidth=1.4, zorder=2
    )
    ax.add_patch(body)
    # Header strip
    hdr_h = 0.42
    hdr = FancyBboxPatch(
        (x, y + h - hdr_h), w, hdr_h,
        boxstyle="round,pad=0.02,rounding_size=0.06",
        facecolor=header_color, edgecolor="#475569", linewidth=1.4, zorder=3
    )
    ax.add_patch(hdr)
    ax.text(
        x + w / 2, y + h - hdr_h / 2, title,
        ha="center", va="center", color="white", fontsize=9.5, fontweight="bold", zorder=4
    )
    line_y = y + h - hdr_h - 0.22
    for col in cols:
        ax.text(x + 0.12, line_y, col, ha="left", va="center", color="#1E293B", fontsize=8, zorder=4)
        line_y -= 0.24


def connect(ax, x1, y1, x2, y2, label="1:N"):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>", color="#64748B", lw=1.3, shrinkA=2, shrinkB=2),
        zorder=1,
    )
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    ax.text(mx, my + 0.1, label, fontsize=7.5, color="#334155", ha="center",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="none", alpha=0.85))


def main():
    fig, ax = plt.subplots(figsize=(15, 9.5), dpi=180)
    ax.set_xlim(0, 15)
    ax.set_ylim(0, 9.5)
    ax.axis("off")
    fig.patch.set_facecolor("#FFFFFF")

    ax.text(
        7.5, 9.15,
        "IPL Player Performance Warehouse — Star Schema & Multi-Grain Fact Model",
        ha="center", va="center", fontsize=14, fontweight="bold", color="#0F172A"
    )

    # Dimensions (Top & Sides)
    draw_table(ax, 0.4, 6.2, 3.0, 2.3, "DIM_SEASON", [
        "PK  season_id (NUMBER)",
        "UK  season_year (NUMBER)",
        "    era_label (VARCHAR2)",
        "    total_matches (NUMBER)",
        "    orange_cap_player (VARCHAR2)",
        "    purple_cap_player (VARCHAR2)",
    ], header_color="#0F766E")

    draw_table(ax, 4.1, 6.2, 3.1, 2.3, "DIM_TEAM", [
        "PK  team_id (NUMBER)",
        "UK  team_canonical (VARCHAR2)",
        "    team_short (VARCHAR2)",
        "    is_active (NUMBER)",
        "    legacy_names (VARCHAR2)",
    ], header_color="#0F766E")

    draw_table(ax, 7.9, 6.2, 3.2, 2.3, "DIM_VENUE", [
        "PK  venue_id (NUMBER)",
        "UK  venue_canonical (VARCHAR2)",
        "    city_clean (VARCHAR2)",
        "    country (VARCHAR2)",
        "    raw_variants_count (NUMBER)",
    ], header_color="#0F766E")

    draw_table(ax, 11.6, 6.2, 3.0, 2.3, "DIM_PLAYER", [
        "PK  player_id (NUMBER)",
        "UK  player_name (VARCHAR2)",
        "    primary_role (VARCHAR2)",
        "    first_season (NUMBER)",
        "    last_season (NUMBER)",
    ], header_color="#0F766E")

    # Conformed Match Dimension (Center Top)
    draw_table(ax, 5.4, 3.55, 4.2, 2.1, "DIM_MATCH", [
        "PK  match_id (NUMBER)",
        "FK  season_id, venue_id",
        "FK  team1_id, team2_id, winner_team_id",
        "FK  player_of_match_id",
        "    match_date, result_type, is_super_over_tie",
    ], header_color="#1D4ED8")

    # Three Fact Tables (Bottom)
    draw_table(ax, 0.4, 0.4, 4.3, 2.6, "FACT_PLAYER_MATCH_BATTING", [
        "PK  (match_id, innings_no, batter_id)",
        "FK  season_id, batting_team_id, opponent_id",
        "    runs_scored, balls_faced, fours, sixes",
        "    dot_balls_faced, is_dismissed, is_not_out",
        "    dismissal_kind, high_score_flag",
        "    (Includes 0-ball non-striker dismissals)",
    ], header_color="#B45309")

    draw_table(ax, 5.2, 0.4, 4.6, 2.6, "FACT_DELIVERIES (Atomic Ball Grain)", [
        "PK  delivery_id (NUMBER)",
        "FK  match_id, season_id, batter_id, bowler_id",
        "FK  non_striker_id, batting_team_id, bowling_team_id",
        "    innings_no, over_num, ball_num, match_phase",
        "    batsman_run, extras_run, bowler_conceded_run",
        "    is_legal_bat_ball, is_legal_bowl_ball, is_bowler_wicket",
    ], header_color="#991B1B")

    draw_table(ax, 10.3, 0.4, 4.3, 2.6, "FACT_PLAYER_MATCH_BOWLING", [
        "PK  (match_id, innings_no, bowler_id)",
        "FK  season_id, bowling_team_id, opponent_id",
        "    legal_balls, runs_conceded, wickets_taken",
        "    dot_balls_bowled, wides_count, noballs_count",
        "    is_3w_haul, is_4w_haul, is_5w_haul",
    ], header_color="#B45309")

    # Relationships
    connect(ax, 1.9, 6.2, 5.4, 4.8)
    connect(ax, 5.65, 6.2, 6.6, 5.65)
    connect(ax, 9.5, 6.2, 8.4, 5.65)
    connect(ax, 13.1, 6.2, 9.6, 4.8)

    connect(ax, 5.4, 4.1, 2.55, 3.0)
    connect(ax, 7.5, 3.55, 7.5, 3.0)
    connect(ax, 9.6, 4.1, 12.45, 3.0)

    connect(ax, 1.6, 6.2, 1.6, 3.0)
    connect(ax, 13.4, 6.2, 13.4, 3.0)

    out_path = Path(__file__).resolve().parent.parent / "docs" / "star_schema_diagram.png"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close()
    print(f"Saved {out_path}")


if __name__ == "__main__":
    main()
