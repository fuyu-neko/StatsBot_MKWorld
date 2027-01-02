"""Draw stats as one image, for the card style of ``/stats`` and ``/h2h``."""

import asyncio
import threading
from io import BytesIO

from common.stats_card import remote
from common.stats_card.data import build_card_data
from common.stats_card.h2h import build_h2h_data
from common.stats_card.h2h_layout import render_h2h
from common.stats_card.layout import render

__all__ = ["create_h2h_card", "create_stats_card"]

# FreeType fonts are shared between cards and must not be used in parallel.
_render_lock = threading.Lock()


def _render_png(render, *args) -> BytesIO:
    with _render_lock:
        image = render(*args)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer


async def create_stats_card(
    player: dict,
    season: int,
    game_mode: str,
    events: list[dict] | None = None,
    period: str | None = None,
) -> BytesIO:
    data = build_card_data(player, season, game_mode, events, period)
    total_players = await remote.fetch_total_players(season, game_mode)
    # Drawing takes a few hundred milliseconds, so keep it off the event loop.
    return await asyncio.to_thread(_render_png, render, data, total_players)


async def create_h2h_card(
    player1: dict, player2: dict, opponent_ids: list[int], season: int, game_mode: str
) -> BytesIO:
    data = build_h2h_data(player1, player2, opponent_ids, season, game_mode)
    return await asyncio.to_thread(_render_png, render_h2h, data)
