"""The commands that came from the MK8DX bot."""

import asyncio
import datetime as dt
from types import SimpleNamespace

import pytest

from cogs import rankings
from cogs.tables import make_table_menu
from common import data_handler
from common import game_config as cfg
from common.lineup import empty_table, parse_lineup
from conftest import MODE
from test_commands import (  # noqa: F401
    PLAYERS,
    SEASON,
    FakeInteraction,
    assert_responded,
    change,
    fake_api,
    fields,
    player,
    run,
)

NAMES = [f"Player {i}" for i in range(12)]


@pytest.fixture
def carol(monkeypatch):
    """Four matches of different tiers and formats, newest first."""
    events = [
        change(4, 5, -50, 5150, 60, 2, 2) | {"tier": "B"},
        change(3, 4, 100, 5200, 110, 1, 9),
        change(2, 3, -50, 5100, 50, 2, 2),
        change(1, 2, 150, 5150, 120, 1, 9) | {"numTeams": 12 // 2},
    ]
    for event in events[:3]:
        event["numTeams"] = cfg.num_players(MODE)  # FFA
    monkeypatch.setitem(PLAYERS, "carol", player(3, "Carol", events))


@pytest.mark.parametrize(
    ("options", "title", "record"),
    [
        ({"tier": "A"}, "Tier A", "2W-1L（+200）"),
        ({"format": "FFA"}, "FFA", "1W-2L（+0）"),
        ({"partner": "bob"}, "with Bob", "0W-2L（-100）"),
        ({"tier": "A", "format": "FFA"}, "Tier A · FFA", "1W-1L（+50）"),
        ({"tier": "A", "last": 1}, "Last 1 · Tier A", "1W-0L（+100）"),
    ],
)
def test_stats_of_some_matches(carol, options, title, record):
    message = run("stats", name="carol", **options)
    assert message.embed.title == f"S{SEASON} Stats · {title} - {cfg.label(MODE)}"
    assert fields(message)["W/L Record"] == record


def test_first_shows_the_start_of_the_season(carol):
    message = run("first", matches=2, name="carol")
    assert message.embed.title == f"S{SEASON} Stats · First 2 - {cfg.label(MODE)}"
    values = fields(message)
    assert values["W/L Record"] == "1W-1L（+100）"
    assert values["MMR"] == "5100"  # after those matches, not today


@pytest.mark.parametrize("style", ["classic", "card"])
def test_options_without_matches(carol, style):
    message = run("stats", name="carol", tier="X", style=style)
    assert message.content == "No matches found for these options."


@pytest.mark.parametrize("command", ["stats", "scores"])
def test_unknown_partner_is_reported(command):
    message = run(command, name="alice", partner="nobody")
    assert message.content == "Player 'nobody' not found."


def test_card_of_some_matches(carol, monkeypatch):
    calls = []

    async def card(player, season, game_mode, events, period):
        calls.append(([e["changeId"] for e in events], period))
        raise RuntimeError

    monkeypatch.setattr("cogs.stats.create_stats_card", card)
    run("stats", name="carol", style="card", partner="bob", last=1)
    run("first", matches=3, name="carol", style="card")
    assert calls == [([4], "Last 1 match · with Bob"), ([3, 2, 1], "First 3 matches")]


def test_scores_of_some_matches(carol):
    message = run("scores", name="carol", tier="A", format="FFA")
    assert message.embed.title == f"S{SEASON} Scores | Tier: A | FFA | " + (
        "In the Last 2 Matches"
    )
    assert fields(message)["Top Score"] == "110"
    message = run("scores", name="carol", format="FFA", partner="bob", tier="B")
    assert "(Tier B, FFA, with Bob)" in message.content


def test_base_of_several_players():
    values = fields(run("base", names="alice, nobody,, bob"))
    assert [v.strip("`\n") for v in values.values()] == [
        "5000", "Player Not Found", "5000", "5000.0"
    ]  # fmt: skip


def test_rank_without_matches(monkeypatch):
    monkeypatch.setitem(PLAYERS, "alice", PLAYERS["alice"] | {"overallRank": 7})
    values = fields(run("rank", names="alice,bob"))
    assert [v.strip("`\n") for v in values.values()] == ["7", "N/A"]


def test_too_many_players():
    message = run("events", names=",".join("a" * 25))
    assert message.content == "Only up to 24 players are supported."


def test_strikes_are_recent_and_not_deleted(monkeypatch):
    now = dt.datetime.now(dt.UTC)

    def strike(change_id, days, reason="Strike"):
        time = (now - dt.timedelta(days=days)).isoformat()
        return {"changeId": change_id, "reason": reason, "time": time, "newMmr": 1}

    strikes = [strike(3, 1, "StrikeDelete"), strike(3, 2), strike(2, 5), strike(1, 40)]
    event = change(3, 1, 10, 5000, 90, 1, 9)  # the same ID as a strike
    dave = player(4, "Dave", [event])
    dave["mmrChanges"] = [*strikes, *dave["mmrChanges"]]
    monkeypatch.setitem(PLAYERS, "dave", dave)
    message = run("strikes", name="dave")
    assert message.embed.description == "1 in the last 30 days"
    time = int((now - dt.timedelta(days=5)).timestamp())
    assert fields(message)["Strike Dates"] == f"<t:{time}:f>"
    assert len(data_handler.get_table_events(dave)) == 1


def test_leaderboard(monkeypatch):
    calls = []

    async def board(season, game_mode, skip, page_size):
        assert_responded()
        calls.append((season, game_mode, skip, page_size))
        ranked = {"id": 1, "name": "a_b_", "mmr": 9000, "overallRank": 11}
        return {"data": [ranked, {"id": 2, "name": "New"}] if skip < 20 else []}

    monkeypatch.setattr(rankings.api, "fetch_leaderboard", board)
    message = run("leaderboard", page=2)
    assert message.embed.description == (
        f"**11.** [a\\_b\\_]({cfg.player_url(1, MODE)}) — 9000"
    )
    assert "on page 3" in run("leaderboard", page=3).content
    assert calls == [(SEASON, MODE, 10, 10), (SEASON, MODE, 20, 10)]


def test_overallinfo(monkeypatch):
    stats = {
        "totalPlayers": 1234, "totalMogis": 56, "averageMmr": 4025, "medianMmr": 3676,
        "divisionData": [{"tier": "Diamond 1", "count": 1}, {"tier": "New", "count": 9}],
    }  # fmt: skip

    async def season_stats(season, game_mode):
        assert_responded()
        return stats

    monkeypatch.setattr(rankings.api, "fetch_season_stats", season_stats)
    message = run("overallinfo")
    assert fields(message)["Total Players"] == "1,234"
    assert message.file.fp.read(4) == b"\x89PNG"
    stats["totalPlayers"] = 0
    assert "No players found" in run("overallinfo").content


def test_maketable():
    lines = run("maketable", table_id=101).content.splitlines()
    assert lines[0] == "!submit 6 A"
    assert lines[1] == "P00 90"
    assert lines[-1] == "P15 80"


@pytest.mark.parametrize(
    "text",
    [
        f"!scoreboard 6 {', '.join(NAMES)}",
        f"Poll ended\n`!scoreboard 6 {', '.join(NAMES)}`\nDecide a host",
        f"text `!scoreboard 6 {','.join(NAMES)}` Decide a host",
        " ".join(
            f"`{i // 2 + 1}.` {NAMES[i]}, {NAMES[i + 1]} (5000 MMR)"
            for i in range(0, 12, 2)
        ),
    ],
)
def test_lineups(text):
    assert parse_lineup(text) == (NAMES, 6)
    assert empty_table(text).splitlines() == [
        "!submit 2 tier",
        *(f"{n} 0" for n in NAMES),
    ]


def test_lineup_of_names_only():
    assert empty_table("a, b ,c") == "!submit size tier\na 0\nb 0\nc 0"
    assert empty_table("!scoreboard 2 a, b, c").startswith("!submit size tier")


@pytest.mark.parametrize("text", ["", "hello", "a," * 1000])
def test_messages_without_a_lineup(text):
    interaction = FakeInteraction()
    message = SimpleNamespace(content=text)
    asyncio.run(make_table_menu.callback(interaction, message))
    (answer,) = interaction.sent
    assert answer.ephemeral
    assert "Could not find a lineup" in answer.content
    assert "Could not find a lineup" in run("lt", lineup=text).content
