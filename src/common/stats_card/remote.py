"""Optional extras for the card. Every fetch returns None instead of failing."""

import logging
import time
from io import BytesIO

import aiohttp
from PIL import Image

from API import get_lounge
from common.constants import get_rank_info

TIMEOUT = aiohttp.ClientTimeout(total=3)
# Imgur answers 429 to the default aiohttp user agent.
HEADERS = {"User-Agent": "StatsBot/1.0"}
EMBLEM_SIZE = (152, 152)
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


async def _download(url: str) -> bytes:
    async with aiohttp.ClientSession(timeout=TIMEOUT, headers=HEADERS) as session:
        async with session.get(url) as response:
            response.raise_for_status()
            return await response.read()


async def fetch_rank_emblem(rank: str | None) -> Image.Image | None:
    url = get_rank_info(rank)["url"] if rank else ""
    if not url:
        return None

    async def fetch():
        image = Image.open(BytesIO(await _download(url))).convert("RGBA")
        return image.resize(EMBLEM_SIZE, Image.Resampling.LANCZOS)

    return await _cached(url, float("inf"), fetch)
