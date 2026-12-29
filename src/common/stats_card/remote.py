"""Optional extras for the card. Every fetch returns None instead of failing."""

import logging
import time

from API import get_lounge

TOTAL_TTL = 60 * 60
RETRY_AFTER = 10 * 60

# key -> (value, time.monotonic() when it expires)
_cache: dict = {}


async def _cached(key, ttl: float, fetch):
    value, expires = _cache.get(key, (None, 0))
    if time.monotonic() < expires:
        return value
    try:
        value = await fetch()
    except Exception as e:
        # Keep using an outdated value, and do not retry on every command.
        logging.warning(f"Stats card: could not fetch {key}: {e or type(e).__name__}")
        ttl = RETRY_AFTER
    _cache[key] = (value, time.monotonic() + ttl)
    return value


async def fetch_total_players(season: int, game_mode: str) -> int | None:
    async def fetch():
        stats = await get_lounge.fetch_season_stats(season, game_mode)
        return stats.get("totalPlayers") if stats else None

    return await _cached(("total players", season, game_mode), TOTAL_TTL, fetch)
