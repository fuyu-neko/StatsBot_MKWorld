import pytest

from common.predict import parse_room, predict_deltas

ROOM = """Room 1 - Player 1's room
`1.` amity, bob (5630 MMR)
`2.` carol, dave (5400 MMR)
"""


def test_parse_room_reads_teams_and_ignores_other_text():
    assert parse_room(ROOM) == [
        {"seed": 1, "names": ["amity", "bob"], "mmr": 5630},
        {"seed": 2, "names": ["carol", "dave"], "mmr": 5400},
    ]


def test_parse_room_accepts_a_single_line():
    # Discord strips newlines from slash command parameters.
    assert parse_room(ROOM.replace("\n", " ")) == parse_room(ROOM)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("nothing useful here", "Could not find"),
        ("1. a (100 MMR)\n3. b (100 MMR)", "contiguous"),
        ("1. a, b (100 MMR)\n2. c (100 MMR)", "same number"),
    ],
)
def test_parse_room_rejects_bad_input(text, message):
    with pytest.raises(ValueError, match=message):
        parse_room(text)


def test_predicted_delta_drops_with_each_worse_finish():
    teams = [
        {"seed": i + 1, "names": ["a", "b"], "mmr": 6000 - i * 100} for i in range(6)
    ]
    grid = predict_deltas(teams)
    assert len(grid) == 6
    for row in grid:
        assert row == sorted(row, reverse=True)
        assert row[0] > 0 > row[-1]


def test_predict_rejects_unsupported_format():
    teams = [{"seed": i + 1, "names": ["a"], "mmr": 5000} for i in range(5)]
    with pytest.raises(ValueError, match="Unsupported format"):
        predict_deltas(teams)
