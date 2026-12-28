from common import game_config as cfg


def _mode_suffix(game_mode: str) -> str:
    """' (24 player)' for a multi-mode game, '' when there is only one mode."""
    display = cfg.mode_display(game_mode)
    return f" ({display})" if display else ""


def _mode_caption(game_mode: str) -> str:
    """' · 24 player' for a multi-mode game, '' when there is only one mode."""
    display = cfg.mode_display(game_mode)
    return f" · {display}" if display else ""
