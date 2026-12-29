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

# 8v8 and 12v12 need 24 players, so they never occur in a 12p-only lounge.
FORMAT_ORDER = [
    name
    for name, size in _FORMAT_TO_TEAM_SIZE.items()
    if cfg.MAX_PLAYERS % size == 0 and cfg.MAX_PLAYERS // size >= 2
]


def derive_format(num_teams: int, game_mode: str) -> str:
    total = 24 if game_mode == "24p" else 12
    if not num_teams or total % num_teams != 0:
        return "?"
    return _TEAM_SIZE_TO_FORMAT.get(total // num_teams, "?")
