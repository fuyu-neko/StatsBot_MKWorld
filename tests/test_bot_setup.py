"""Load the real cogs and check the commands Discord would receive."""

import asyncio

import discord
import pytest
from discord.ext import commands

from main import StatsBot, cogs

STATS_COMMANDS = {
    "averagemmr", "calc", "dd", "fc", "fs", "h2h", "lastmatch", "md", "mmr",
    "namelog", "partner", "peakmmr", "predict", "scores", "stats", "streak",
    "table", "tiers", "wd",
    "base", "events", "first", "leaderboard", "lt", "maketable", "overallinfo",
    "rank", "strikes",
}  # fmt: skip


ALIASES = {"peak": "peakmmr", "ts": "tiers", "lm": "lastmatch"}


@pytest.fixture(scope="module")
def payloads() -> dict[str, dict]:
    async def load():
        bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
        async with bot:
            for extension in cogs:
                await bot.load_extension(extension)
            return {
                c.name: c.to_dict(bot.tree)
                for c in bot.tree.get_commands(type=discord.AppCommandType.chat_input)
            }

    return asyncio.run(load())


def test_all_commands_are_registered(payloads):
    assert set(payloads) == STATS_COMMANDS | set(ALIASES) | {"data", "channel_game"}


def test_every_game_can_be_chosen(payloads):
    modes = {}
    for name, payload in payloads.items():
        for option in payload["options"]:
            if option["name"] == "game_mode":
                modes[name] = [(c["name"], c["value"]) for c in option["choices"]]
                assert not option.get("required")
    assert len(modes) == 24
    for choices in modes.values():
        assert choices == [
            ("MKWorld 24p", "24p"),
            ("MKWorld 12p", "12p"),
            ("MK8DX", "mk8dx"),
        ]


def test_the_bot_only_receives_what_slash_commands_need():
    assert [name for name, enabled in StatsBot().intents if enabled] == ["guilds"]


def test_descriptions_fit_both_games(payloads):
    assert not [n for n, p in payloads.items() if "MKWorld" in p["description"]]


@pytest.mark.parametrize(("name", "original"), ALIASES.items())
def test_second_names_have_the_same_options(payloads, name, original):
    assert payloads[name]["options"] == payloads[original]["options"]
    assert payloads[name]["description"] == f"Same as /{original}"


def test_make_table_is_in_the_message_menu():
    async def menus():
        bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
        async with bot:
            await bot.load_extension("cogs.tables")
            kind = discord.AppCommandType.message
            before = [c.name for c in bot.tree.get_commands(type=kind)]
            await bot.unload_extension("cogs.tables")
            return before, bot.tree.get_commands(type=kind)

    assert asyncio.run(menus()) == (["Make table"], [])
