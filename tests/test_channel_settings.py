"""The default game of a channel: how it is stored, used and changed."""

import asyncio
import sqlite3
from types import SimpleNamespace

import pytest
from discord import app_commands

from cogs.settings import ChannelGame
from common import channel_settings as settings
from common import game_config as cfg
from conftest import CHANNEL_ID
from test_commands import PLAYERS, FakeInteraction, fake_api, run  # noqa: F401


@pytest.fixture(autouse=True)
def database(monkeypatch, tmp_path):
    """An empty database in a folder that does not exist yet."""
    path = tmp_path / "data" / "settings.db"
    monkeypatch.setattr(settings, "DATABASE_PATH", path)
    monkeypatch.setattr(settings, "_modes", {})
    return path


def channel(channel_id, parent_id=None):
    return SimpleNamespace(
        channel_id=channel_id,
        channel=SimpleNamespace(id=channel_id, parent_id=parent_id),
    )


def resolve(channel_id, parent_id=None, given=None):
    return settings.resolve_mode(channel(channel_id, parent_id), given)


def test_order_of_the_defaults():
    asyncio.run(settings.set_mode(1, "mk8dx"))
    assert resolve(1, given="12p") == "12p"
    assert resolve(1) == "mk8dx"
    assert resolve(2) == "24p"


def test_threads_follow_their_channel_unless_they_have_their_own():
    asyncio.run(settings.set_mode(1, "mk8dx"))
    assert resolve(10, parent_id=1) == "mk8dx"
    asyncio.run(settings.set_mode(10, "12p"))
    assert resolve(10, parent_id=1) == "12p"
    assert resolve(1) == "mk8dx"


def test_private_messages_have_no_channel():
    interaction = SimpleNamespace(channel_id=None, channel=None)
    assert settings.resolve_mode(interaction, None) == "24p"


def test_settings_survive_a_restart():
    asyncio.run(settings.set_mode(1, "mk8dx"))
    asyncio.run(settings.set_mode(2, "12p"))
    asyncio.run(settings.set_mode(1, "12p"))
    asyncio.run(settings.set_mode(2, None))
    settings._modes.clear()
    settings.load()
    assert settings._modes == {1: "12p"}


def test_first_start_and_unknown_modes(database):
    settings.load()
    assert settings._modes == {}
    with sqlite3.connect(database) as connection:
        connection.execute("INSERT INTO channel_modes VALUES (1, 'removed')")
    connection.close()
    settings.load()
    assert settings._modes == {}


def test_a_failed_save_is_not_used(monkeypatch):
    def fail(*_):
        raise sqlite3.OperationalError("disk full")

    monkeypatch.setattr(settings, "_save", fail)
    with pytest.raises(sqlite3.OperationalError):
        asyncio.run(settings.set_mode(1, "mk8dx"))
    assert resolve(1) == "24p"


def use(name, **kwargs):
    interaction = FakeInteraction()
    command = getattr(ChannelGame, name)
    asyncio.run(command.callback(ChannelGame(bot=None), interaction, **kwargs))
    (message,) = interaction.sent
    return message.content


def test_commands_follow_the_setting():
    assert "**MKWorld 24p** by default (no game" in use("show")
    assert "**MK8DX** by default" in use("set_game", game_mode="mk8dx")
    assert use("show").endswith("**MK8DX** by default.")
    assert run("stats").embed.title == "S4 Stats - MK8DX"
    assert run("stats", game_mode="12p").embed.title == "S4 Stats - MKWorld12P"
    assert "**MKWorld 24p** by default" in use("reset")
    assert run("stats").embed.title == "S4 Stats - MKWorld24P"


@pytest.mark.parametrize(
    ("setting", "asked"),
    [(None, ["24p", "12p"]), ("12p", ["24p", "12p"]), ("mk8dx", ["mk8dx"])],
)
def test_lastmatch_searches_the_game_of_the_channel(monkeypatch, setting, asked):
    modes = []

    async def by_discord(discord_id, season, game_mode):
        modes.append(game_mode)
        return PLAYERS["alice"]

    api = "fetch_player_info_by_discord"
    monkeypatch.setattr(settings, "_modes", {CHANNEL_ID: setting} if setting else {})
    monkeypatch.setattr("API.get_lounge." + api, by_discord)
    run("lastmatch")
    assert modes == asked


@pytest.mark.parametrize(
    ("setting", "players", "expected"),
    [
        ("24p", 12, "12p"),
        ("12p", 24, "24p"),
        ("mk8dx", 12, "mk8dx"),
        ("mk8dx", 24, "24p"),
    ],
)
def test_predict_uses_a_mode_of_the_room_size(monkeypatch, setting, players, expected):
    modes = []

    async def by_discord(discord_id, season, game_mode):
        modes.append(game_mode)
        return PLAYERS["alice"]

    monkeypatch.setattr(settings, "_modes", {CHANNEL_ID: setting})
    monkeypatch.setattr("API.get_lounge.fetch_player_by_discord", by_discord)
    room = " ".join(f"{i}. p{i} (5000 MMR)" for i in range(1, players))
    run("predict", text=f"{room} {players}. Alice (5000 MMR)")
    assert modes == [expected]


@pytest.mark.parametrize("command", ["namelog", "fc"])
def test_profile_links_follow_the_setting(monkeypatch, command):
    monkeypatch.setattr(settings, "_modes", {CHANNEL_ID: "mk8dx"})
    assert run(command).embed.url == cfg.player_url(1, "mk8dx")


@pytest.mark.parametrize("name", ["set_game", "reset"])
@pytest.mark.parametrize("allowed", [True, False])
def test_changes_need_the_manage_channels_permission(name, allowed):
    (check,) = getattr(ChannelGame, name).checks
    interaction = SimpleNamespace(permissions=SimpleNamespace(manage_channels=allowed))
    if allowed:
        assert check(interaction)
    else:
        with pytest.raises(app_commands.MissingPermissions):
            check(interaction)


def test_everyone_can_see_the_setting():
    assert ChannelGame.show.checks == []
