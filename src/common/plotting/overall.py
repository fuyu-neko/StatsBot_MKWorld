from io import BytesIO

import matplotlib
from matplotlib.figure import Figure

from common import game_config as cfg
from common.plotting.labels import _mode_suffix
from common.ranks import BAND_COLORS


def _share(count: int, total: int) -> str:
    return "<0.1%" if 0 < count / total < 0.0005 else f"{count / total:.1%}"


def create_overall_plot(
    divisions: list[tuple[str, int]], season: int, game_mode: str
) -> BytesIO:
    """Bars of how many players each rank has. ``divisions`` is highest first."""
    matplotlib.rcParams.update(
        matplotlib.rc_params_from_file("src/common/lounge_style.mplstyle")
    )
    names = [name for name, _ in divisions]
    counts = [count for _, count in divisions]
    total = sum(counts) or 1

    fig = Figure(figsize=(10, 1.1 + 0.36 * len(divisions)))
    ax = fig.add_subplot()
    bars = ax.barh(
        names,
        counts,
        color=[BAND_COLORS.get(name.split()[0], "#7D8396") for name in names],
        # Master is nearly black, so the bars need an outline
        edgecolor="white",
        linewidth=0.6,
        height=0.72,
    )
    ax.bar_label(
        bars,
        labels=[f"{count:,} ({_share(count, total)})" for count in counts],
        padding=6,
        color="white",
        fontsize=10,
    )
    ax.invert_yaxis()
    ax.margins(x=0.16)
    ax.grid(False)
    ax.xaxis.set_visible(False)
    ax.tick_params(axis="y", length=0, colors="white", labelsize=11)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_title(
        f"{cfg.display_name(game_mode)} Season {season}{_mode_suffix(game_mode)} "
        "Players by Rank",
        color="white",
        fontsize=13,
    )
    fig.tight_layout()

    image = BytesIO()
    fig.savefig(image, format="png")
    image.seek(0)
    return image
