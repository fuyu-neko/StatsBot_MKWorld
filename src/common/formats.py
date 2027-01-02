from common import game_config as cfg

_FORMAT_TO_TEAM_SIZE = {
    "FFA": 1,
    "2v2": 2,
    "3v3": 3,
    "4v4": 4,
    "6v6": 6,
    "8v8": 8,
    "12v12": 12,
}

_TEAM_SIZE_TO_FORMAT = {size: name for name, size in _FORMAT_TO_TEAM_SIZE.items()}

FORMAT_ORDER = list(_FORMAT_TO_TEAM_SIZE)

TIER_ORDER = [
    "SQ",
    "X",
    "S",
    "AB",
    "A",
    "B",
    "BC",
    "C",
    "CD",
    "D",
    "DE",
    "E",
    "EF",
    "F",
]


def player_heading(player: dict, suffix: str = "") -> str:
    """The name and country above an embed. The country is not always set."""
    country = player.get("countryCode")
    return f"### {player['name']}{suffix}" + (f" [{country}]" if country else "")


def decimal_or_na(value: float | None) -> str:
    return "N/A" if value is None else f"{value:.1f}"


def derive_format(num_teams: int, game_mode: str) -> str:
    total = cfg.num_players(game_mode)
    if not num_teams or total % num_teams != 0:
        return "?"
    return _TEAM_SIZE_TO_FORMAT.get(total // num_teams, "?")
