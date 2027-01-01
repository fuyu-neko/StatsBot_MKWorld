import asyncio
from concurrent.futures import ThreadPoolExecutor
from functools import partial

import matplotlib

matplotlib.use("Agg")

from common.plotting.breakdown import create_formats_plot, create_tiers_plot
from common.plotting.h2h import create_h2h_plot
from common.plotting.mmr import create_plot
from common.plotting.overall import create_overall_plot
from common.plotting.partner import create_partner_plot
from common.plotting.scores import create_scores_plot
from common.plotting.streak import create_streak_plot

# matplotlib is not thread-safe, so plots are drawn one at a time.
_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="plot")


async def draw(create, *args, **kwargs):
    """Run one of the functions below without blocking the other commands."""
    return await asyncio.get_running_loop().run_in_executor(
        _executor, partial(create, *args, **kwargs)
    )


__all__ = [
    "create_formats_plot",
    "create_h2h_plot",
    "create_overall_plot",
    "create_partner_plot",
    "create_plot",
    "create_scores_plot",
    "create_streak_plot",
    "create_tiers_plot",
    "draw",
]
