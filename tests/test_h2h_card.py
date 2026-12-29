"""The card style of /h2h: its numbers, its drawing and its fallbacks."""

import copy

import pytest
from PIL import Image

from cogs import compare
from common import constants
from common import game_config as cfg
from common.command_options import CARD, CLASSIC
from common.stats_card.h2h import build_h2h_data
from common.stats_card.h2h_layout import _ordinal, render_h2h
from test_commands import MODE, PLAYERS, SEASON, change, fake_api, player, run  # noqa: F401

SIZE = (2400, 1520)


def pair(**changes):
    """Alice and Bob; ``changes`` apply to Bob."""
    players = copy.deepcopy([PLAYERS["alice"], PLAYERS["bob"]])
    players[1].update(changes)
    return players


def card(players=None, opponent_ids=(103, 101)):
    return build_h2h_data(*(players or pair()), list(opponent_ids), SEASON, MODE)


def season(data):
    return {line.label: (line.values, line.leader) for line in data.season}


def test_card_is_one_image():
    message = run("h2h", name1="alice", name2="bob", style=CARD)
    assert not hasattr(message, "embed")
    assert Image.open(message.file.fp).size == SIZE
    assert "Alice vs Bob" in message.file.description


@pytest.mark.parametrize("style", [{}, {"style": CLASSIC}])
def test_classic_is_the_default(style):
    assert "Head-to-Head" in run("h2h", name1="alice", name2="bob", **style).embed.title


def test_classic_is_sent_when_the_card_fails(monkeypatch, caplog):
    async def fail(*_):
        raise RuntimeError("broken")

    monkeypatch.setattr(compare, "create_h2h_card", fail)
    message = run("h2h", name1="alice", name2="bob", style=CARD)
    assert "Head-to-Head" in message.embed.title
    assert "broken" in caplog.text


def test_players_without_a_match_against_each_other_get_a_message(monkeypatch):
    events = [change(102, 3, -80, 4820, 85, 2, 1)]
    monkeypatch.setitem(PLAYERS, "carol", player(2, "Carol", events))
    message = run("h2h", name1="alice", name2="carol", style=CARD)
    assert "only played" in message.content


def test_record_only_counts_matches_against_each_other():
    data = card()
    alice, bob = data.sides
    assert (data.matches, alice.wins, data.ties, bob.wins) == (2, 2, 0, 0)
    assert (alice.average, bob.average) == (95, 65)
    assert (data.team_events, data.team_wins, data.team_losses) == (1, 0, 1)
    assert (alice.team_average, bob.team_average) == (80, 85)


def test_the_place_decides_the_winner_and_not_the_score():
    players = pair()
    # Table 101: Bob keeps the lower score but takes first place
    players[0]["mmrChanges"][2]["rank"] = 2
    players[1]["mmrChanges"][2]["rank"] = 1
    # Table 103: same place
    players[1]["mmrChanges"][0]["rank"] = 1
    data = card(players)
    assert [side.wins for side in data.sides] == [0, 1]
    assert data.ties == 1


def test_biggest_win_by_score():
    win = card().sides[0].biggest_win
    assert (win.margin, win.score, win.other_score) == (40, 100, 60)
    assert (win.date, win.tier) == ("Jul 4", "A")
    assert card().sides[1].biggest_win is None


def test_the_newest_biggest_win_is_shown():
    players = pair()
    players[1]["mmrChanges"][2]["score"] = 50
    assert card(players).sides[0].biggest_win.date == "Jul 4"


def test_season_table_marks_the_better_value():
    lines = season(card(pair(maxMmr=5000, winRate=0.9)))
    assert lines["Peak MMR"] == (("5,120", "5,000"), 0)
    assert lines["Season gain"] == (("+70", "−230"), 0)
    assert lines["Win rate"] == (("66.7%", "90.0%"), 1)
    assert lines["Top score"] == (("100", "85"), 0)
    assert lines["1st places"] == (("2", "0"), 0)


def test_season_table_marks_nobody_when_there_is_no_better_value():
    # 90.04 and 90.0 both read 90.0; more events are not better
    players = pair(averageScore=90.04, maxMmr=None)
    del players[1]["mmrChanges"][1]
    lines = season(card(players))
    assert lines["Avg score"] == (("90.0", "90.0"), None)
    assert lines["Peak MMR"] == (("5,120", "N/A"), None)
    assert lines["Events"] == (("3", "2"), None)


def test_meetings_are_the_newest_five():
    def events(rank):
        return [change(i, 20 - i, 5, 5000, 90, rank, 9) for i in range(8)]

    players = [player(1, "Alice", events(1)), player(2, "Bob", events(2))]
    data = card(players, range(8))
    assert [m.date for m in data.meetings] == [f"Jul {20 - i}" for i in range(5)]
    assert data.meetings[0].ranks == (1, 2)


@pytest.mark.parametrize(
    "changes",
    [
        {"name": "A very long name that never fits", "rank": "Grandmaster"},
        {"name": "とても長い名前のプレイヤー", "countryCode": None},
        {"countryCode": "ZZ", "overallRank": 12345, "rank": "Grandmaster"},
        {"rank": "Placement", "maxMmr": None, "overallRank": None},
        {"mmr": 0, "rank": "Iron 1"},
        {"mmr": 20000, "winRate": 1},
    ],
)
def test_unusual_players_can_be_drawn(changes):
    assert render_h2h(card(pair(**changes))).size == SIZE


def test_players_without_teammate_matches_can_be_drawn():
    players = pair()
    for each in players:
        del each["mmrChanges"][1]
    data = card(players)
    assert (data.team_events, data.sides[0].team_average) == (0, None)
    assert render_h2h(data).size == SIZE


def test_a_single_match_without_other_changes_can_be_drawn():
    players = pair()
    for each in players:
        each["mmrChanges"] = each["mmrChanges"][:1]
    assert render_h2h(card(players, [103])).size == SIZE


def test_every_rank_can_be_crossed_in_one_season():
    bounds = constants.get_mmr_definition(SEASON, MODE)
    events = [
        change(i, 1 + i, 5, bound + 10, 90, 1, 9) for i, bound in enumerate(bounds)
    ][::-1]
    players = [player(1, "Alice", events), player(2, "Bob", events)]
    assert render_h2h(card(players, [e["changeId"] for e in events])).size == SIZE


def test_title_names_the_mode_or_the_game():
    mode = MODE if cfg.HAS_GAME_MODE_CHOICE else "MK8DX"
    assert card().title == f"Season {SEASON} · {mode}"


@pytest.mark.parametrize(
    ("number", "text"),
    [(1, "1st"), (2, "2nd"), (3, "3rd"), (4, "4th"), (11, "11th"), (12, "12th")]
    + [(13, "13th"), (21, "21st"), (22, "22nd"), (24, "24th")],
)
def test_ordinals(number, text):
    assert _ordinal(number) == text
