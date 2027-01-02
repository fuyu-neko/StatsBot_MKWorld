"""The default game mode of each Discord channel, kept in a small database."""

import asyncio
import logging
import os
import sqlite3
from contextlib import closing
from pathlib import Path

import discord

from common import game_config as cfg

DATABASE_PATH = Path(os.getenv("DATABASE_PATH", "data/settings.db"))

# channel ID -> game mode, so that commands never wait for the disk
_modes: dict[int, str] = {}


def _connect() -> sqlite3.Connection:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.execute(
        "CREATE TABLE IF NOT EXISTS channel_modes "
        "(channel_id INTEGER PRIMARY KEY, game_mode TEXT NOT NULL)"
    )
    return connection


def load() -> None:
    with closing(_connect()) as connection:
        rows = connection.execute("SELECT channel_id, game_mode FROM channel_modes")
        modes = {channel: mode for channel, mode in rows if mode in cfg.GAME_MODES}
    _modes.clear()
    _modes.update(modes)
    logging.info(f"Loaded the game of {len(_modes)} channels from {DATABASE_PATH}")


def _save(channel_id: int, game_mode: str | None) -> None:
    with closing(_connect()) as connection, connection:
        if game_mode is None:
            connection.execute(
                "DELETE FROM channel_modes WHERE channel_id = ?", (channel_id,)
            )
        else:
            connection.execute(
                "INSERT OR REPLACE INTO channel_modes VALUES (?, ?)",
                (channel_id, game_mode),
            )


async def set_mode(channel_id: int, game_mode: str | None) -> None:
    """Save the default of a channel; None removes it."""
    await asyncio.to_thread(_save, channel_id, game_mode)
    if game_mode is None:
        _modes.pop(channel_id, None)
    else:
        _modes[channel_id] = game_mode


def get_mode(interaction: discord.Interaction) -> str | None:
    """The setting of this channel. Threads follow their parent channel."""
    parent_id = getattr(interaction.channel, "parent_id", None)
    return _modes.get(interaction.channel_id) or _modes.get(parent_id)


def resolve_mode(interaction: discord.Interaction, game_mode: str | None) -> str:
    """The mode given to the command, or else the default of the channel."""
    return game_mode or get_mode(interaction) or cfg.DEFAULT_GAME_MODE
