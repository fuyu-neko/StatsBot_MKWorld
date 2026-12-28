import pytest

from common.calculation import calc_mmr_deltas


def make_table(mmrs: list[int], players_per_team: int, ranks: list[int] | None = None):
    ranks = ranks or list(range(1, len(mmrs) + 1))
    return {
        "numPlayers": len(mmrs) * players_per_team,
        "numTeams": len(mmrs),
        "teams": [
            {"rank": rank, "scores": [{"prevMmr": mmr}] * players_per_team}
            for mmr, rank in zip(mmrs, ranks)
        ],
    }


def test_equal_teams_gain_and_lose_the_same():
    assert calc_mmr_deltas(make_table([5000, 5000], 6)) == [100, -100]


def test_equal_mmr_is_symmetric_across_placements():
    deltas = calc_mmr_deltas(make_table([5000] * 12, 2))
    assert deltas == [220, 180, 140, 100, 60, 20, -20, -60, -100, -140, -180, -220]


def test_underdog_gains_more_than_favourite():
    underdog = calc_mmr_deltas(make_table([3000, 8000], 6))[0]
    favourite = calc_mmr_deltas(make_table([8000, 3000], 6))[0]
    assert underdog > 100 > favourite > 0


def test_tie_between_equal_teams_changes_nothing():
    assert calc_mmr_deltas(make_table([5000, 5000], 6, ranks=[1, 1])) == [0, 0]


def test_tie_moves_mmr_towards_the_weaker_team():
    weaker, stronger = calc_mmr_deltas(make_table([4000, 6000], 6, ranks=[1, 1]))
    assert weaker > 0
    assert stronger == -weaker


@pytest.mark.parametrize(
    ("num_teams", "players_per_team"),
    [(12, 1), (6, 2), (4, 3), (3, 4), (2, 6)]
    + [(24, 1), (12, 2), (8, 3), (6, 4), (4, 6), (3, 8), (2, 12)],
)
def test_every_lounge_format_is_supported(num_teams, players_per_team):
    deltas = calc_mmr_deltas(make_table([5000] * num_teams, players_per_team))
    assert len(deltas) == num_teams
    assert sum(deltas) == 0
