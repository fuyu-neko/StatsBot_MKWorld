from common import constants_mk8dx, constants_mkworld
from common import game_config as cfg
from common.ranks import RANK_DATA, RANK_ORDER, get_rank_info, rank_index

_GAMES = {cfg.MKWORLD: constants_mkworld, cfg.MK8DX: constants_mk8dx}


def _constants(game_mode: str):
    return _GAMES[cfg.game_of(game_mode)]


def min_season(game_mode: str) -> int:
    return _constants(game_mode).MIN_SEASON


def get_rank(mmr: int, season: int, game_mode: str) -> str:
    return _constants(game_mode).get_rank(mmr, season, game_mode)


def get_mmr_definition(season: int, game_mode: str) -> list[int]:
    return _constants(game_mode).get_mmr_definition(season, game_mode)


def get_mmr_colors(season: int, game_mode: str) -> list[str]:
    return _constants(game_mode).get_mmr_colors(season, game_mode)


def get_subrank_lines(season: int, game_mode: str) -> list[int]:
    return _constants(game_mode).get_subrank_lines(season, game_mode)


__all__ = [
    "RANK_DATA",
    "RANK_ORDER",
    "format_mmr_delta",
    "get_country_flag",
    "get_mmr_colors",
    "get_mmr_definition",
    "get_rank",
    "get_rank_data",
    "get_rank_info",
    "get_subrank_lines",
    "min_season",
    "rank_index",
]


def get_rank_data(season: int | None = None) -> dict:
    return RANK_DATA


def get_country_flag(code: str) -> str:
    if not code or len(code) != 2:
        return ""
    return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in code.upper())


def format_mmr_delta(delta: int) -> str:
    return f"+{delta}" if delta >= 0 else str(delta)
