import asyncio
import re

from API import get_lounge as api_lounge


async def fetch_player(search_value: str | int, season: int, game_mode: str):
    # FC形式: XXXX-XXXX-XXXX (4桁-4桁-4桁, 計12桁)
    if re.fullmatch(r"\d{4}-\d{4}-\d{4}", search_value):
        return await api_lounge.fetch_player_by_fc(search_value, season, game_mode)

    # 数字のみの場合
    if search_value.isdigit():
        if len(search_value) >= 17:
            return await api_lounge.fetch_player_by_discord(
                search_value, season, game_mode
            )
        else:
            return await api_lounge.fetch_player_by_mkcid(
                int(search_value), season, game_mode
            )

    # 文字列の場合
    return await api_lounge.fetch_player_by_name(search_value, season, game_mode)


async def fetch_player_info(search_value: str | int, season: int, game_mode: str):
    # FC形式: XXXX-XXXX-XXXX (4桁-4桁-4桁, 計12桁)
    if re.fullmatch(r"\d{4}-\d{4}-\d{4}", search_value):
        return await api_lounge.fetch_player_info_by_fc(search_value, season, game_mode)

    # 数字のみの場合
    if search_value.isdigit():
        if len(search_value) >= 17:
            return await api_lounge.fetch_player_info_by_discord(
                search_value, season, game_mode
            )
        else:
            return await api_lounge.fetch_player_info_by_mkcid(
                int(search_value), season, game_mode
            )

    # 文字列の場合
    return await api_lounge.fetch_player_info_by_name(search_value, season, game_mode)


async def fetch_player_infos(names: list[str], season: int, game_mode: str) -> list:
    return await asyncio.gather(
        *(fetch_player_info(name, season, game_mode) for name in names)
    )


def _without_deleted(player: dict, reason: str) -> list[dict]:
    """Return the changes of a kind, newest first, without deleted ones.

    Deleting a table keeps its "Table" entry in the history and adds a
    "TableDelete" entry with the same changeId. Strikes work the same way.
    """
    changes = player.get("mmrChanges", [])
    deleted = {
        e.get("changeId") for e in changes if e.get("reason") == f"{reason}Delete"
    }
    return [
        e
        for e in changes
        if e.get("reason") == reason and e.get("changeId") not in deleted
    ]


def get_table_events(player: dict) -> list[dict]:
    return _without_deleted(player, "Table")


def get_strikes(player: dict) -> list[dict]:
    return _without_deleted(player, "Strike")
