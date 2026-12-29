"""Draw a player's season as one image, for the card style of ``/stats``."""

import asyncio
import threading
from io import BytesIO

from common.stats_card import remote
from common.stats_card.data import build_card_data
from common.stats_card.layout import render

__all__ = ["create_stats_card"]

# FreeType fonts are shared between cards and must not be used in parallel.
_render_lock = threading.Lock()


def _render_png(*args) -> BytesIO:
    with _render_lock:
        image = render(*args)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer


async def create_stats_card(
    player: dict, season: int, game_mode: str, last: int | None = None
) -> BytesIO:
    data = build_card_data(player, season, game_mode, last)
    total_players, emblem, next_emblem = await asyncio.gather(
        remote.fetch_total_players(season, game_mode),
        remote.fetch_rank_emblem(data.rank),
        remote.fetch_rank_emblem(data.next_rank),
    )
    # Drawing takes a few hundred milliseconds, so keep it off the event loop.
    return await asyncio.to_thread(
        _render_png, data, total_players, emblem, next_emblem
    )
