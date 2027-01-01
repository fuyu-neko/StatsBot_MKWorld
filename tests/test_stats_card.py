"""The card style of /stats: its numbers, its drawing and its fallbacks."""

import asyncio
import copy
import logging

import pytest
from PIL import Image

import cogs.stats
from common import constants
from common import data_handler
from common import game_config as cfg
from common.ranks import RANK_DATA, RANK_ORDER
from common.stats_card import layout, remote
from common.stats_card.canvas import load_emblem, load_flag
from common.stats_card.data import build_card_data
from test_commands import MODE, PLAYERS, SEASON, change, fake_api, fields, player, run  # noqa: F401


@pytest.fixture(autouse=True)
def fake_remote(monkeypatch):
    """No network: every season has 2000 players."""
    calls = []

    async def season_stats(season, game_mode):
        calls.append((season, game_mode))
        return {"totalPlayers": 2000}

    monkeypatch.setattr(remote, "_cache", {})
    monkeypatch.setattr(remote.get_lounge, "fetch_season_stats", season_stats)
    return calls


def alice(**changes):
    return {**copy.deepcopy(PLAYERS["alice"]), **changes}


def card(source=None, **kwargs):
    return build_card_data(source or alice(), SEASON, MODE, **kwargs)


def image_of(message):
    return Image.open(message.file.fp)


def test_card_is_one_image_with_a_profile_link():
    message = run("stats", name="alice", style="card")
    assert not hasattr(message, "embed")
    assert image_of(message).size == (2400, 1350)
    assert "Alice" in message.file.description
    assert [b.url for b in message.view.children] == [cfg.player_url(1, MODE)]


@pytest.mark.parametrize("style", [{}, {"style": "classic"}])
def test_classic_is_the_default(style):
    assert fields(run("stats", name="alice", **style))["MMR"] == "5070"


def test_classic_is_sent_when_the_card_fails(monkeypatch, caplog):
    async def fail(*_):
        raise RuntimeError("broken")

    monkeypatch.setattr(cogs.stats, "create_stats_card", fail)
    message = run("stats", name="alice", style="card")
    assert fields(message)["MMR"] == "5070"
    assert "broken" in caplog.text


def test_classic_is_sent_when_every_match_was_deleted(monkeypatch, caplog):
    event = change(101, 2, 100, 5100, 90, 1, 9)
    deleted = {"changeId": 101, "reason": "TableDelete", "newMmr": 5000}
    monkeypatch.setitem(PLAYERS, "carol", player(3, "Carol", [deleted, event]))
    assert run("stats", name="carol", style="card").embed
    assert not [r for r in caplog.records if r.levelno >= logging.ERROR]


def test_card_is_drawn_without_the_total_players(monkeypatch):
    async def fail(*_):
        raise TimeoutError

    monkeypatch.setattr(remote.get_lounge, "fetch_season_stats", fail)
    assert image_of(run("stats", name="alice", style="card")).size == (2400, 1350)


def test_season_values():
    data = card()
    assert (data.events, data.wins, data.losses, data.ties) == (3, 2, 1, 0)
    assert data.history == [5000, 5100, 5020, 5070]
    assert (data.net, data.peak) == (70, 5120)
    assert (data.top_score, data.first_places) == (100, 2)
    assert data.recent == [100, -80, 50]
    assert (data.largest_gain, data.largest_loss) == (100, -80)
    assert data.streak == "1 win"
    assert data.period == "This season"
    assert [(row.label, row.events, row.mmr_delta) for row in data.tiers] == [
        ("A", 3, 70)
    ]


def test_chosen_matches_limit_every_value():
    events = data_handler.get_table_events(alice())[:2]
    data = card(events=events, period="Last 2 matches")
    assert (data.events, data.wins, data.losses) == (2, 1, 1)
    assert data.history == [5100, 5020, 5070]
    assert (data.net, data.peak) == (-30, 5070)
    assert data.average == 90
    assert data.largest_gain == 50
    assert data.period == "Last 2 matches"


def test_deleted_matches_are_not_counted():
    source = alice()
    deleted = {"changeId": 103, "reason": "TableDelete", "newMmr": 5020}
    source["mmrChanges"].insert(0, deleted)
    data = card(source)
    assert data.events == 2
    assert data.recent == [100, -80]
    assert data.streak == "1 loss"


@pytest.mark.parametrize(
    ("deltas", "streak"),
    [([5, 5, -5], "2 wins"), ([-5, -5, -5], "3 losses"), ([0, 5], "None")],
)
def test_streak(deltas, streak):
    events = [change(i, 1, delta, 5000, 90, 1, 9) for i, delta in enumerate(deltas)]
    assert card(player(3, "Carol", events)).streak == streak


def test_only_the_most_played_tiers_are_listed():
    events = []
    for size, tier in enumerate(["S", "A", "B", "C", "D"], start=1):
        for _ in range(size):
            event = change(len(events), 1, 5, 5000, 90, 1, 9)
            events.append({**event, "tier": tier})
    rows = card(player(3, "Carol", events)).tiers
    assert [row.label for row in rows] == ["D", "C", "B", "A"]


def test_progress_to_the_next_rank():
    bounds = constants.get_mmr_definition(SEASON, MODE)
    middle = (bounds[1] + bounds[2]) // 2
    data = card(alice(mmr=middle))
    assert (data.band, data.next_rank) == ("Bronze", "Silver")
    assert data.to_next == bounds[2] - middle
    assert data.progress == pytest.approx(0.5)


def test_highest_rank_has_no_next_rank():
    bound = constants.get_mmr_definition(SEASON, MODE)[-1]
    data = card(alice(mmr=bound, rank="Grandmaster"))
    assert (data.next_rank, data.progress) == (None, 1)


@pytest.mark.parametrize(
    "changes",
    [
        {"name": "A very long name that never fits", "rank": "Grandmaster"},
        {"name": "とても長い名前", "countryCode": None},
        {"countryCode": "ZZ", "rank": "Sapphire 2"},
        {"rank": "Placement", "maxMmr": None, "largestGain": None},
        {"mmr": 0, "overallRank": 1500, "partnerAverage": 80.5},
        {"mmr": 20000, "rank": "Grandmaster", "winRate": 1},
    ],
)
@pytest.mark.parametrize("last", [None, 1])
def test_unusual_players_can_be_drawn(changes, last):
    events = data_handler.get_table_events(alice())[:last] if last else None
    data = card(alice(**changes), events=events, period="Last 1 match")
    assert layout.render(data, 2000).size == (2400, 1350)


def test_every_rank_has_a_color():
    assert list(layout.RANK_COLORS) == RANK_ORDER


def test_flags():
    assert load_flag("JP").size == load_flag("us").size
    assert load_flag("ZZ") is None
    assert load_flag(None) is None


def test_every_rank_has_its_own_emblem():
    emblems = [load_emblem(rank) for rank in RANK_ORDER]
    assert {emblem.size for emblem in emblems} == {(152, 152)}
    assert len({emblem.tobytes() for emblem in emblems}) == len(RANK_ORDER)


@pytest.mark.parametrize("rank", [rank for rank in RANK_DATA if RANK_DATA[rank]["url"]])
def test_reported_ranks_use_the_emblem_of_their_rank(rank):
    assert load_emblem(rank) is load_emblem(rank) is not None
    assert load_emblem(rank).tobytes() == load_emblem(rank.split()[0]).tobytes()


@pytest.mark.parametrize("rank", ["Placement", "Ranked", "Unknown", "", None])
def test_other_ranks_have_no_emblem(rank):
    assert load_emblem(rank) is None


def test_total_players_are_cached(fake_remote):
    for _ in range(2):
        run("stats", name="alice", style="card")
    assert fake_remote == [(SEASON, MODE)]


def test_a_failed_fetch_is_not_retried_at_once(monkeypatch):
    calls = []

    async def fail(*args):
        calls.append(args)
        raise TimeoutError

    monkeypatch.setattr(remote.get_lounge, "fetch_season_stats", fail)
    for _ in range(2):
        assert asyncio.run(remote.fetch_total_players(SEASON, MODE)) is None
    assert len(calls) == 1


@pytest.mark.parametrize("above", [20, 200, 400, 600, 800, 1000])
def test_a_late_peak_does_not_cover_the_rank_names(monkeypatch, above):
    """The peak is the newest match, at different heights within a rank band."""
    peak = constants.get_mmr_definition(SEASON, MODE)[-2] + above
    low = peak - 2500
    changes = [
        change(i, 1 + i, 100, low + 100 * i, 90, 1, 9) for i in reversed(range(26))
    ]
    source = {**player(3, "Carol", changes), "maxMmr": peak}
    texts = []
    draw = layout.Canvas.text

    def record(canvas, x, y, text, size, color, weight=400, align="left", spacing=0.0):
        width = draw(canvas, x, y, text, size, color, weight, align, spacing)
        left = x - {"left": 0, "center": width / 2, "right": width}[align]
        texts.append((text, left, left + width, y))
        return width

    monkeypatch.setattr(layout.Canvas, "text", record)
    layout.render(card(source))

    _, left, right, y = next(t for t in texts if t[0].startswith("Peak 1"))
    names = [t for t in texts if t[0] in RANK_ORDER and t[1] > 900 and t[3] < 290]
    assert names
    for name, start, end, name_y in names:
        apart = right <= start or end <= left or abs(name_y - y) >= 18
        assert apart, f"the peak covers {name}"


def test_a_long_period_does_not_reach_the_mmr_change(monkeypatch):
    drawn = {}
    original = layout.Canvas.text

    def text(self, x, y, content, *args, **kwargs):
        width = original(self, x, y, content, *args, **kwargs)
        drawn[content] = (x, width)
        return width

    monkeypatch.setattr(layout.Canvas, "text", text)
    period = "First 1000 matches · Tier SQ · 12v12 · with " + "W" * 16
    events = data_handler.get_table_events(alice())
    layout.render(card(events=events, period=period), 2000)
    x, width = drawn[period]
    assert x + width < 1060
    assert "Overall " not in drawn
