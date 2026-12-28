"""Rank thresholds of both games, independent of the GAME being served."""

import pytest

from common import constants_mk8dx, constants_mkworld
from common.ranks import UNKNOWN_RANK, get_rank_info, rank_index


@pytest.mark.parametrize(
    ("mmr", "season", "mode", "expected"),
    [
        (0, 3, "24p", "Iron"),
        (1999, 3, "24p", "Iron"),
        (2000, 3, "24p", "Bronze"),
        (15499, 3, "24p", "Master"),
        (15500, 3, "24p", "Grandmaster"),
        (15000, 3, "12p", "Grandmaster"),
        (9999, 4, "12p", "Platinum"),
        (10000, 4, "12p", "Sapphire"),
        (11500, 4, "12p", "Ruby"),
        (13000, 4, "12p", "Diamond"),
        (14500, 4, "12p", "Master"),
        (15499, 4, "12p", "Master"),
        (15500, 4, "12p", "Grandmaster"),
        (15500, 4, "24p", "Grandmaster"),
        (13500, 1, "12p", "Grandmaster"),
        (13500, 2, "12p", "Master"),
        (-50, 3, "24p", "Iron"),
        (5000, 0, "24p", "Placement"),
    ],
)
def test_mkworld_rank(mmr, season, mode, expected):
    assert constants_mkworld.get_rank(mmr, season, mode) == expected


@pytest.mark.parametrize("mode", ["12p", "24p"])
def test_mkworld_future_season_uses_latest_thresholds(mode):
    latest = constants_mkworld.get_mmr_definition(4, mode)
    assert constants_mkworld.get_mmr_definition(99, mode) == latest


@pytest.mark.parametrize(
    ("mmr", "season", "expected"),
    [
        (3999, 4, "Iron"),
        (4000, 4, "Bronze"),
        (1000, 5, "Iron 2"),
        (11000, 7, "Sapphire 2"),  # season 7 reuses the season 6 table
        (12000, 8, "Ruby 1"),
        (17000, 99, "Grandmaster"),
        (5000, 3, "Placement"),
    ],
)
def test_mk8dx_rank(mmr, season, expected):
    assert constants_mk8dx.get_rank(mmr, season, "12p") == expected


@pytest.mark.parametrize("season", [4, 5, 6, 7, 8])
def test_mk8dx_bands_and_colours_line_up(season):
    bands = constants_mk8dx.get_mmr_definition(season, "12p")
    assert bands == sorted(bands)
    assert len(bands) == len(constants_mk8dx.get_mmr_colors(season, "12p"))


def test_rank_lookup_tolerates_sub_ranks_and_unknown_names():
    assert rank_index("Gold 2") == rank_index("Gold")
    assert rank_index("Nope") == -1
    assert get_rank_info("Master 1") == get_rank_info("Master")
    assert get_rank_info("Nope") == UNKNOWN_RANK
