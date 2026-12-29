import logging
from datetime import datetime, timedelta, timezone

import aiohttp

from common import game_config as cfg

HTTP_TIMEOUT = aiohttp.ClientTimeout(total=10)


class LoungeAPIError(Exception):
    """The Lounge API could not be reached or failed to answer."""


async def _get(path: str, **params):
    """Return the JSON response, or None if the requested item does not exist."""
    url = f"{cfg.SITE_URL}/api/{path}"
    logging.debug(f"Fetching {url} with {params}")
    try:
        async with aiohttp.ClientSession(timeout=HTTP_TIMEOUT) as session:
            async with session.get(url, params=params) as response:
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
    return await _get_for_game("player", season, game_mode, name=player_name)


async def fetch_player_by_mkcid(mkcid: int, season: int, game_mode: str):
    return await _get_for_game("player", season, game_mode, mkcid=mkcid)


async def fetch_player_by_discord(discord_id: str, season: int, game_mode: str):
    return await _get_for_game("player", season, game_mode, discordId=discord_id)


async def fetch_player_by_fc(fc: str, season: int, game_mode: str):
    return await _get_for_game("player", season, game_mode, fc=fc)


async def fetch_player_info_by_name(name: str, season: int, game_mode: str):
    return await _get_for_game("player/details", season, game_mode, name=name)


async def fetch_player_info_by_mkcid(mkcid: int, season: int, game_mode: str):
    return await _get_for_game("player/details", season, game_mode, mkcid=mkcid)


async def fetch_player_info_by_discord(discord_id: str, season: int, game_mode: str):
    return await _get_for_game(
        "player/details", season, game_mode, discordId=discord_id
    )


async def fetch_player_info_by_fc(fc: str, season: int, game_mode: str):
    return await _get_for_game("player/details", season, game_mode, fc=fc)


async def fetch_season_stats(season: int, game_mode: str):
    return await _get_for_game("player/stats", season, game_mode)


async def fetch_table(table_id: int):
    return await _get("table", tableId=table_id)
