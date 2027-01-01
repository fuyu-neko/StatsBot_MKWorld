"""Settings of both lounges.

A game mode ("24p", "12p" or "mk8dx") is what a command works on, and everything
that differs between the lounges is looked up from it. ``GAME`` only decides
which modes this process offers and which one is used by default.
"""

import os

from dotenv import load_dotenv

load_dotenv()

MKWORLD = "mkworld"
MK8DX = "mk8dx"

_DISPLAY_NAMES = {MKWORLD: "MKWorld", MK8DX: "MK8DX"}

# The first mode of a game is its default.
_MODES = {
    "24p": {"game": MKWORLD, "api": "mkworld24p", "players": 24},
    "12p": {"game": MKWORLD, "api": "mkworld12p", "players": 12},
    "mk8dx": {"game": MK8DX, "api": "mk8dx", "players": 12},
}


def _resolve_game() -> str:
    game = os.getenv("GAME", MKWORLD).strip().lower()
    if game not in _DISPLAY_NAMES:
        raise RuntimeError(
            f"GAME must be one of {', '.join(sorted(_DISPLAY_NAMES))}, got '{game}'"
        )
    return game


GAME = _resolve_game()

DISPLAY_NAME: str = _DISPLAY_NAMES[GAME]
GAME_MODES: tuple[str, ...] = tuple(m for m, s in _MODES.items() if s["game"] == GAME)
DEFAULT_GAME_MODE: str = GAME_MODES[0]
HAS_GAME_MODE_CHOICE: bool = len(GAME_MODES) > 1

SITE_URL: str = os.getenv("WEBSITE_URL", "https://lounge.mkcentral.com").rstrip("/")


def game_of(game_mode: str) -> str:
    return _MODES[game_mode]["game"]


def display_name(game_mode: str) -> str:
    return _DISPLAY_NAMES[game_of(game_mode)]


def num_players(game_mode: str) -> int:
    return _MODES[game_mode]["players"]


def api_game(game_mode: str) -> str:
    return _MODES[game_mode]["api"]


def mode_from_api(api_name: str | None) -> str:
    """The game mode of a table, from the ``game`` the API reports for it."""
    for mode, settings in _MODES.items():
        if settings["api"] == api_name:
            return mode
    return DEFAULT_GAME_MODE


def current_season(game_mode: str) -> int:
    """``CURRENT_SEASON_MKWORLD`` or ``CURRENT_SEASON_MK8DX``.

    ``CURRENT_SEASON`` is the fallback for the game selected by ``GAME``.
    """
    game = game_of(game_mode)
    key = f"CURRENT_SEASON_{game.upper()}"
    season = os.getenv(key) or (os.getenv("CURRENT_SEASON") if game == GAME else None)
    if not season:
        raise RuntimeError(f"{key} is not set in environment")
    return int(season)


def resolve_season(season: int | None, game_mode: str) -> int:
    return current_season(game_mode) if season is None else season


def player_url(player_id: int | str, game_mode: str) -> str:
    game = game_of(game_mode)
    url = f"{SITE_URL}/{game}/PlayerDetails/{player_id}"
    if game == MKWORLD:
        url += f"?p={game_mode[0]}"
    return url


def table_url(table_id: int | str, game_mode: str) -> str:
    return f"{SITE_URL}/{game_of(game_mode)}/TableDetails/{table_id}"


def label(game_mode: str) -> str:
    """ "MKWorld24P" or "MK8DX", which has a single mode."""
    if game_of(game_mode) == MKWORLD:
        return f"{display_name(game_mode)}{game_mode.upper()}"
    return display_name(game_mode)


def short_label(game_mode: str) -> str:
    """ "24p", or "MK8DX", which has a single mode."""
    return game_mode if game_of(game_mode) == MKWORLD else display_name(game_mode)


def mode_display(game_mode: str) -> str | None:
    if game_of(game_mode) == MKWORLD:
        return f"{num_players(game_mode)} player"
    return None
