"""Load the real cogs and check the commands Discord would receive."""

import asyncio

import discord
import pytest
from discord.ext import commands

from common import game_config as cfg

STATS_COMMANDS = {
    "averagemmr", "calc", "dd", "fc", "fs", "h2h", "lastmatch", "md", "mmr",
    "namelog", "partner", "peakmmr", "predict", "scores", "stats", "streak",
    "table", "tiers", "wd",
}  # fmt: skip


@pytest.fixture(scope="module")
def payloads() -> dict[str, dict]:
    async def load():
        bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
        async with bot:
            for extension in ("cogs.stats", "cogs.staff"):
                await bot.load_extension(extension)
            return {c.name: c.to_dict(bot.tree) for c in bot.tree.get_commands()}

    return asyncio.run(load())


def test_all_commands_are_registered(payloads):
    assert set(payloads) == STATS_COMMANDS | {"data"}


def test_game_mode_option_only_appears_when_there_is_a_choice(payloads):
    options = {option["name"]: option for option in payloads["stats"]["options"]}
    assert ("game_mode" in options) == cfg.HAS_GAME_MODE_CHOICE
    if cfg.HAS_GAME_MODE_CHOICE:
        choices = [choice["value"] for choice in options["game_mode"]["choices"]]
        assert choices == ["24p", "12p"]
