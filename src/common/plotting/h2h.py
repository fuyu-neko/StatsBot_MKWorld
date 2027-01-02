from io import BytesIO

import matplotlib
import matplotlib.gridspec as gridspec
import matplotlib.image as mpimg
import matplotlib.patches as mpatches
from matplotlib.figure import Figure
from mpl_toolkits.axes_grid1.inset_locator import inset_axes

from common import game_config as cfg
from common.plotting.labels import _mode_caption, _mode_suffix


def create_h2h_plot(
    stats: dict,
    season: int,
    game_mode: str,
):
    b = BytesIO()

    matplotlib.rcParams.update(
        matplotlib.rc_params_from_file("src/common/lounge_style.mplstyle")
    )

    mode_suffix = _mode_suffix(game_mode)

    p1, p2 = stats["p1_name"], stats["p2_name"]
    recent = stats["recent"]

    # --- Layout sizing ---
    header_h = 0.45
    title_h = 0.30
    body_h = 2.6  # player columns flanking the H2H block
    highlight_h = 1.0
    recent_rows = len(recent)
    recent_h = 0.40 * (recent_rows + 1) if recent_rows else 0.0

    fig_height = header_h + title_h + body_h + highlight_h + recent_h + 0.4
    fig = Figure(figsize=(11, fig_height))
    gs = gridspec.GridSpec(
        5,
        1,
        height_ratios=[
            header_h,
            title_h,
            body_h,
            highlight_h,
            max(recent_h, 0.001),
        ],
        hspace=0.18,
        figure=fig,
    )

    # --- Header ---
    ax_header = fig.add_subplot(gs[0])
    ax_header.set_axis_off()
    try:
        favicon = mpimg.imread("src/common/favicon.ico")
        ax_inset = inset_axes(
            ax_header,
            width="4%",
            height="80%",
            loc="center left",
            borderpad=0.5,
        )
        ax_inset.imshow(favicon)
        ax_inset.set_axis_off()
    except Exception:
        pass
    ax_header.text(
        0.08,
        0.5,
        f"MKCentral {cfg.display_name(game_mode)} Lounge",
        transform=ax_header.transAxes,
        fontsize=13,
        fontweight="bold",
        color="white",
        verticalalignment="center",
    )
    ax_header.axhline(y=0, color="white", linewidth=0.5, alpha=0.3)

    # --- Title ---
    ax_title = fig.add_subplot(gs[1])
    ax_title.set_axis_off()
    title_text = f"Season {season}{mode_suffix} Head-to-Head"
    ax_title.text(
        0.5,
        0.5,
        title_text,
        transform=ax_title.transAxes,
        fontsize=11,
        color="white",
        horizontalalignment="center",
        verticalalignment="center",
    )

    # --- Body: P1 stats | center H2H | P2 stats ---
    gs_body = gs[2].subgridspec(1, 3, width_ratios=[1, 1, 1], wspace=0.05)

    def _draw_player_column(ax, name, country, mmr, avg_score, avg_rank, mmr_delta):
        ax.set_axis_off()
        flag = f" [{country}]" if country else ""
        ax.text(
            0.5,
            0.93,
            f"{name}{flag}",
            transform=ax.transAxes,
            ha="center",
            va="center",
            color="white",
            fontsize=14,
            fontweight="bold",
        )
        if mmr is not None:
            ax.text(
                0.5,
                0.83,
                f"{mmr:,} mmr",
                transform=ax.transAxes,
                ha="center",
                va="center",
                color="#9CCBD6",
                fontsize=9,
            )
        # Stat 1: avg score
        ax.text(
            0.5,
            0.62,
            f"{avg_score:.2f}",
            transform=ax.transAxes,
            ha="center",
            va="center",
            color="white",
            fontsize=20,
            fontweight="bold",
        )
        ax.text(
            0.5,
            0.52,
            "avg score",
            transform=ax.transAxes,
            ha="center",
            va="center",
            color="#9CCBD6",
            fontsize=9,
        )
        # Stat 2: avg placement
        ax.text(
            0.5,
            0.36,
            f"{avg_rank:.2f}",
            transform=ax.transAxes,
            ha="center",
            va="center",
            color="white",
            fontsize=20,
            fontweight="bold",
        )
        ax.text(
            0.5,
            0.26,
            "avg placement",
            transform=ax.transAxes,
            ha="center",
            va="center",
            color="#9CCBD6",
            fontsize=9,
        )
        # Stat 3: mmr delta
        delta_color = (
            "#7CFF9E" if mmr_delta > 0 else ("#FF7C8A" if mmr_delta < 0 else "white")
        )
        ax.text(
            0.5,
            0.10,
            f"{mmr_delta:+,d}",
            transform=ax.transAxes,
            ha="center",
            va="center",
            color=delta_color,
            fontsize=20,
            fontweight="bold",
        )
        ax.text(
            0.5,
            0.00,
            "mmr delta",
            transform=ax.transAxes,
            ha="center",
            va="center",
            color="#9CCBD6",
            fontsize=9,
        )

    ax_p1 = fig.add_subplot(gs_body[0])
    _draw_player_column(
        ax_p1,
        p1,
        stats.get("p1_country", ""),
        stats.get("p1_mmr"),
        stats["p1_avg_score"],
        stats["p1_avg_rank"],
        stats["p1_mmr_delta"],
    )

    ax_center = fig.add_subplot(gs_body[1])
    ax_center.set_axis_off()
    h2h_str = f"{stats['p1_beats_p2']}-{stats['ties']}-{stats['p2_beats_p1']}"
    ax_center.text(
        0.5,
        0.62,
        h2h_str,
        transform=ax_center.transAxes,
        ha="center",
        va="center",
        color="white",
        fontsize=28,
        fontweight="bold",
    )
    ax_center.text(
        0.5,
        0.48,
        "head-to-head record",
        transform=ax_center.transAxes,
        ha="center",
        va="center",
        color="white",
        fontsize=11,
    )
    sub_caption = (
        f"S{season}{_mode_caption(game_mode)} · "
        f"{stats['shared']} opponent match" + ("es" if stats["shared"] != 1 else "")
    )
    ax_center.text(
        0.5,
        0.36,
        sub_caption,
        transform=ax_center.transAxes,
        ha="center",
        va="center",
        color="#9CCBD6",
        fontsize=8,
    )

    ax_p2 = fig.add_subplot(gs_body[2])
    _draw_player_column(
        ax_p2,
        p2,
        stats.get("p2_country", ""),
        stats.get("p2_mmr"),
        stats["p2_avg_score"],
        stats["p2_avg_rank"],
        stats["p2_mmr_delta"],
    )

    # --- Highlight cards: biggest win per player ---
    gs_high = gs[3].subgridspec(1, 2, wspace=0.04)

    def _short(n, max_len=12):
        return n if len(n) <= max_len else n[: max_len - 1] + "…"

    def _draw_highlight(ax, owner, win, other):
        ax.set_axis_off()
        ax.add_patch(
            mpatches.FancyBboxPatch(
                (0.01, 0.05),
                0.98,
                0.9,
                boxstyle="round,pad=0.01,rounding_size=0.02",
                linewidth=0.8,
                edgecolor="#3a5a8a",
                facecolor="#0a2d61",
                transform=ax.transAxes,
            )
        )
        ax.text(
            0.04,
            0.78,
            f"{owner}'s largest score differential",
            transform=ax.transAxes,
            ha="left",
            va="center",
            color="white",
            fontsize=11,
            fontweight="bold",
        )
        if win:
            meta_parts = [win["date"], f"tier {win['tier']}"]
            if win.get("table_id") is not None:
                meta_parts.append(f"table {win['table_id']}")
            ax.text(
                0.04,
                0.50,
                " · ".join(meta_parts),
                transform=ax.transAxes,
                ha="left",
                va="center",
                color="#9CCBD6",
                fontsize=9,
            )
            line = (
                f"{_short(owner)} scored {win['my_score']} vs "
                f"{_short(other)}'s {win['other_score']}  "
                f"(+{win['diff']} diff)"
            )
            ax.text(
                0.04,
                0.22,
                line,
                transform=ax.transAxes,
                ha="left",
                va="center",
                color="white",
                fontsize=9,
            )
        else:
            ax.text(
                0.04,
                0.40,
                "No matches where this player outscored the other.",
                transform=ax.transAxes,
                ha="left",
                va="center",
                color="#9CCBD6",
                fontsize=9,
            )

    ax_h1 = fig.add_subplot(gs_high[0])
    _draw_highlight(ax_h1, p1, stats.get("p1_biggest_win"), p2)
    ax_h2 = fig.add_subplot(gs_high[1])
    _draw_highlight(ax_h2, p2, stats.get("p2_biggest_win"), p1)

    # --- Recent matches ---
    if recent:
        ax_rec = fig.add_subplot(gs[4])
        ax_rec.set_axis_off()
        n1, n2 = _short(p1, 10), _short(p2, 10)
        rec_headers = [
            "Date",
            "Tier",
            f"{n1}\nScore (Δ)",
            f"{n2}\nScore (Δ)",
            f"{n1}\nRank",
            f"{n2}\nRank",
        ]
        rec_cells = []
        for r in recent:
            rec_cells.append(
                [
                    r["date"],
                    r["tier"],
                    f"{r['p1_score']} ({r['p1_delta']:+d})",
                    f"{r['p2_score']} ({r['p2_delta']:+d})",
                    f"{r['p1_rank']}",
                    f"{r['p2_rank']}",
                ]
            )
        rec_table = ax_rec.table(
            cellText=rec_cells,
            colLabels=rec_headers,
            cellLoc="center",
            bbox=[0, 0, 1, 1],
        )
        rec_table.auto_set_font_size(False)
        rec_table.set_fontsize(10)
        n_cols = len(rec_headers)
        for col in range(n_cols):
            h = rec_table[(0, col)]
            h.set_facecolor("#08234a")
            h.set_edgecolor("white")
            h.set_text_props(color="white", fontweight="bold")
        for row_i in range(1, len(rec_cells) + 1):
            for col in range(n_cols):
                cell = rec_table[(row_i, col)]
                cell.set_edgecolor("#3a5a8a")
                cell.set_linewidth(0.5)
                cell.set_facecolor("#0a2d61" if row_i % 2 == 1 else "#0d3674")
                cell.set_text_props(color="white")
            # color delta values in score columns
            for col, key in ((2, "p1_delta"), (3, "p2_delta")):
                delta = recent[row_i - 1][key]
                if delta > 0:
                    rec_table[(row_i, col)].set_text_props(
                        color="#7CFF9E", fontweight="bold"
                    )
                elif delta < 0:
                    rec_table[(row_i, col)].set_text_props(
                        color="#FF7C8A", fontweight="bold"
                    )

    fig.savefig(b, format="png", bbox_inches="tight", dpi=150, pad_inches=0.1)
    b.seek(0)
    fig.clf()

    return b
