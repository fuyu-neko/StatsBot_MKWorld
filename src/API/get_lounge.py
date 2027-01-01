import asyncio
import logging
import time
from collections import OrderedDict
from datetime import datetime, timedelta, timezone

import aiohttp

from common import game_config as cfg

HTTP_TIMEOUT = aiohttp.ClientTimeout(total=10)
MAX_CONNECTIONS = 8

# A player is often looked up several times in a row. The answers are large, so
# only a few are kept, and only briefly to show new matches soon.
CACHE_TTL = 60
CACHE_SIZE = 32

_session: aiohttp.ClientSession | None = None
# (path, parameters) -> (task, time.monotonic() when it expires)
_cache: OrderedDict = OrderedDict()


class LoungeAPIError(Exception):
    """The Lounge API could not be reached or failed to answer."""


def _get_session() -> aiohttp.ClientSession:
    """One session for all requests, so that connections are reused."""
    global _session
    if _session is None or _session.closed:
        _session = aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(limit=MAX_CONNECTIONS),
            cookie_jar=aiohttp.DummyCookieJar(),
        )
    return _session


async def close() -> None:
    global _session
    _cache.clear()
    if _session is not None:
        await _session.close()
        _session = None


async def _get(path: str, **params):
    """Return the JSON response, or None if the requested item does not exist."""
    url = f"{cfg.SITE_URL}/api/{path}"
    logging.debug(f"Fetching {url} with {params}")
    try:
        async with _get_session().get(
            url, params=params, timeout=HTTP_TIMEOUT
        ) as response:
            # The API answers 400 for invalid values such as a non-numeric ID.
            if response.status in (400, 404):
                return None
            response.raise_for_status()
            data = await response.json()
    except (aiohttp.ClientError, TimeoutError) as e:
        raise LoungeAPIError(f"{path}: {e or type(e).__name__}") from e
    logging.debug(f"Received {path}: {data}")
    return data


async def _get_for_game(path: str, season: int, game_mode: str, **params):
    return await _get(path, **params, season=str(season), game=cfg.api_game(game_mode))


async def _get_shared(path: str, season: int, game_mode: str, **params):
    """Like ``_get_for_game``, but shares recent and running requests.

    The result is shared between commands and must not be changed.
    """
    key = (path, season, game_mode, *params.items())
    task, expires = _cache.get(key, (None, 0))
    if task is None or time.monotonic() >= expires:
        task = asyncio.create_task(_get_for_game(path, season, game_mode, **params))
        _cache[key] = (task, time.monotonic() + CACHE_TTL)
        while len(_cache) > CACHE_SIZE:
            _cache.popitem(last=False)
    _cache.move_to_end(key)

    def forget():
        if _cache.get(key, (None, 0))[0] is task:
            del _cache[key]

    try:
        # A cancelled command must not stop the request for the others.
        player = await asyncio.shield(task)
    except LoungeAPIError:
        forget()
        raise
    if player is None:
        forget()
    return player


async def fetch_strikes(player_name: str, season: int, game_mode: str):
    from_date = datetime.now(timezone.utc) - timedelta(days=30)
    return await _get_for_game(
        "penalty/list",
        season,
        game_mode,
        name=player_name,
        isStrike="true",
        **{"from": from_date.isoformat()},
    )


async def fetch_all_strikes(name: str, season: int, game_mode: str):
    return await _get_for_game(
        "penalty/list", season, game_mode, name=name, isStrike="true"
    )


async def fetch_player_by_name(player_name: str, season: int, game_mode: str):
    return await _get_shared("player", season, game_mode, name=player_name)


async def fetch_player_by_mkcid(mkcid: int, season: int, game_mode: str):
    return await _get_shared("player", season, game_mode, mkcid=mkcid)


async def fetch_player_by_discord(discord_id: str, season: int, game_mode: str):
    return await _get_shared("player", season, game_mode, discordId=discord_id)


async def fetch_player_by_fc(fc: str, season: int, game_mode: str):
    return await _get_shared("player", season, game_mode, fc=fc)


async def fetch_player_info_by_name(name: str, season: int, game_mode: str):
    return await _get_shared("player/details", season, game_mode, name=name)


async def fetch_player_info_by_mkcid(mkcid: int, season: int, game_mode: str):
    return await _get_shared("player/details", season, game_mode, mkcid=mkcid)


async def fetch_player_info_by_discord(discord_id: str, season: int, game_mode: str):
    return await _get_shared("player/details", season, game_mode, discordId=discord_id)


async def fetch_player_info_by_fc(fc: str, season: int, game_mode: str):
    return await _get_shared("player/details", season, game_mode, fc=fc)


async def fetch_season_stats(season: int, game_mode: str):
    return await _get_shared("player/stats", season, game_mode)


async def fetch_leaderboard(season: int, game_mode: str, skip: int, page_size: int):
    return await _get_shared(
        "player/leaderboard", season, game_mode, skip=skip, pageSize=page_size
    )


async def fetch_table(table_id: int):
    return await _get("table", tableId=table_id)
