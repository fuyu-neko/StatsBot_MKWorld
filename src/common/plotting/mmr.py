from io import BytesIO

import matplotlib
import matplotlib.gridspec as gridspec
import matplotlib.image as mpimg
import numpy as np
from matplotlib.figure import Figure
from mpl_toolkits.axes_grid1.inset_locator import inset_axes

from common import game_config as cfg
from common.constants import (
    get_mmr_colors,
    get_mmr_definition,
    get_rank,
    get_subrank_lines,
    rank_index,
)
from common.plotting.labels import _mode_suffix


def create_plot(mmrhistory: list, season: int, player_name: str, game_mode: str):
    b = BytesIO()

    # Seasons 0-1 ran a single ladder, so the mode is not worth showing.
    mode_suffix = "" if season <= 1 else _mode_suffix(game_mode)

    ranks = get_mmr_definition(season, game_mode)
    colors = get_mmr_colors(season, game_mode)
    subrank_lines = get_subrank_lines(season, game_mode)

    matplotlib.rcParams.update(
        matplotlib.rc_params_from_file("src/common/lounge_style.mplstyle")
    )

    fig = Figure(figsize=(10, 6.5))
    gs = gridspec.GridSpec(
        3, 1, height_ratios=[0.10, 0.06, 1.0], hspace=0.0, figure=fig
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
    title_text = f"Season{season} : {player_name}"
    title_text = f"Season{season}{mode_suffix} : {player_name}"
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

    # --- Main chart ---
    ax = fig.add_subplot(gs[2])
    xs = np.arange(len(mmrhistory))

    # Glow effect: thick semi-transparent line + thin line on top
    ax.plot(
        mmrhistory,
        color="white",
        linewidth=4.0,
        alpha=0.18,
        solid_capstyle="round",
    )
    ax.plot(mmrhistory, color="snow", linewidth=1.4, solid_capstyle="round")

    xmin, xmax, ymin, ymax = ax.axis()
    ax.set_ylabel("MMR")
    ax.grid(
        True,
        "both",
        "both",
        color="snow",
        linestyle=":",
        alpha=0.25,
        linewidth=0.5,
    )

    # Hide top and right spines
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Smaller tick labels
    ax.tick_params(axis="both", labelsize=8)

    for i in range(len(ranks)):
        if ranks[i] > ymax:
            continue
        maxfill = ymax
        if i + 1 < len(ranks):
            if ranks[i] < ymin and ranks[i + 1] < ymin:
                continue
            if ranks[i + 1] < ymax:
                maxfill = ranks[i + 1]
        if ranks[i] < ymin:
            minfill = ymin
        else:
            minfill = ranks[i]
        if season == 0:
            ax.fill_between(xs, minfill, maxfill, color="#0E0B0B")
        else:
            ax.fill_between(xs, minfill, maxfill, color=colors[i])

    # Sub-ranks (e.g. Iron 1 / Iron 2) share a band, split by a divider line.
    visible_lines = [line for line in subrank_lines if ymin <= line <= ymax]
    if visible_lines:
        ax.hlines(visible_lines, xmin, xmax, colors="snow", linewidth=1)

    ax.fill_between(xs, ymin, mmrhistory, facecolor="#212121", alpha=0.4)

    # --- Rank milestone & Peak MMR annotations ---
    peak_mmr = max(mmrhistory)
    peak_idx = mmrhistory.index(peak_mmr)

    # Detect first time reaching each rank tier
    highest_rank_idx = -1
    milestones = []  # list of (x, mmr, rank_name)
    for idx, mmr_val in enumerate(mmrhistory):
        rank_name = get_rank(mmr_val, season, game_mode)
        ri = rank_index(rank_name)
        if ri > highest_rank_idx:
            highest_rank_idx = ri
            milestones.append((idx, mmr_val, rank_name))

    # Draw milestone markers (skip the very first point)
    for mx, my, mrank in milestones:
        if mx == 0:
            continue
        ax.plot(mx, my, "o", color="white", markersize=5, zorder=5)
        ax.annotate(
            f"Event #{mx + 1}\n{mrank}",
            xy=(mx, my),
            xytext=(0, 12),
            textcoords="offset points",
            fontsize=6,
            color="white",
            ha="center",
            va="bottom",
            bbox=dict(
                boxstyle="round,pad=0.2",
                facecolor="#0a2d61",
                edgecolor="white",
                alpha=0.7,
                linewidth=0.5,
            ),
        )

    # Peak MMR marker
    ax.plot(peak_idx, peak_mmr, "*", color="#FFD700", markersize=10, zorder=5)
    ax.annotate(
        f"Peak MMR\n{peak_mmr}",
        xy=(peak_idx, peak_mmr),
        xytext=(0, 14),
        textcoords="offset points",
        fontsize=7,
        fontweight="bold",
        color="#FFD700",
        ha="center",
        va="bottom",
        bbox=dict(
            boxstyle="round,pad=0.2",
            facecolor="#0a2d61",
            edgecolor="#FFD700",
            alpha=0.7,
            linewidth=0.5,
        ),
    )

    fig.savefig(b, format="png", bbox_inches="tight", dpi=150)
    b.seek(0)
    fig.clf()

    return b
