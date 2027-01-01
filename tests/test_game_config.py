"""Every game mode works in one process, whatever ``GAME`` is set to."""

import pytest

from cogs import matches
from common import constants
from common import game_config as cfg
from common.stats_card.data import build_card_data
from test_commands import PLAYERS, fake_api, run, table  # noqa: F401

SITE = "https://lounge.example.test"
MODES = ["24p", "12p", "mk8dx"]


@pytest.mark.parametrize(
    ("mode", "api", "label", "short", "display", "player_url", "table_url"),
    [
        (
            "24p", "mkworld24p", "MKWorld24P", "24p", "24 player",
            "/mkworld/PlayerDetails/7?p=2", "/mkworld/TableDetails/9",
        ),
        (
            "12p", "mkworld12p", "MKWorld12P", "12p", "12 player",
            "/mkworld/PlayerDetails/7?p=1", "/mkworld/TableDetails/9",
        ),
        (
            "mk8dx", "mk8dx", "MK8DX", "MK8DX", None,
            "/mk8dx/PlayerDetails/7", "/mk8dx/TableDetails/9",
        ),
    ],
)  # fmt: skip
def test_mode_settings(mode, api, label, short, display, player_url, table_url):
    assert cfg.api_game(mode) == api
    assert cfg.mode_from_api(api) == mode
    assert cfg.label(mode) == label
    assert cfg.short_label(mode) == short
    assert cfg.mode_display(mode) == display
    assert cfg.player_url(7, mode) == SITE + player_url
    assert cfg.table_url(9, mode) == SITE + table_url


@pytest.mark.parametrize("api_name", [None, "mkworld", "new game"])
def test_unknown_api_game_falls_back_to_the_default(api_name):
    assert cfg.mode_from_api(api_name) == cfg.DEFAULT_GAME_MODE


def test_ranks_follow_the_mode():
    assert constants.get_rank(12000, 8, "mk8dx") == "Ruby 1"
    assert constants.get_rank(12000, 4, "24p") == "Ruby"
    assert constants.get_subrank_lines(8, "mk8dx") != []
    assert constants.get_subrank_lines(4, "24p") == []


def test_each_game_has_its_own_current_season(monkeypatch):
    monkeypatch.setenv("CURRENT_SEASON_MKWORLD", "4")
    monkeypatch.setenv("CURRENT_SEASON_MK8DX", "16")
    assert [cfg.current_season(mode) for mode in MODES] == [4, 4, 16]
    assert cfg.resolve_season(None, "mk8dx") == 16
    assert cfg.resolve_season(7, "mk8dx") == 7
    assert cfg.resolve_season(0, "24p") == 0


def test_current_season_is_only_a_fallback_for_the_selected_game(monkeypatch):
    monkeypatch.setenv("CURRENT_SEASON", "9")
    for game in ("MKWORLD", "MK8DX"):
        monkeypatch.delenv(f"CURRENT_SEASON_{game}", raising=False)
    assert cfg.current_season(cfg.DEFAULT_GAME_MODE) == 9
    other = next(mode for mode in MODES if cfg.game_of(mode) != cfg.GAME)
    with pytest.raises(RuntimeError, match="CURRENT_SEASON_MK"):
        cfg.current_season(other)


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(
    "command", ["stats", "mmr", "averagemmr", "peakmmr", "tiers", "fs", "streak", "md"]
)
def test_commands_work_for_every_mode(monkeypatch, command, mode):
    monkeypatch.setenv("CURRENT_SEASON_MKWORLD", "4")
    monkeypatch.setenv("CURRENT_SEASON_MK8DX", "16")
    embed = run(command, game_mode=mode).embed
    season = 16 if mode == "mk8dx" else 4
    assert embed.title.startswith(f"S{season} ")
    assert embed.title.endswith(f" - {cfg.label(mode)}")
    if embed.url:
        assert embed.url == cfg.player_url(1, mode)


@pytest.mark.parametrize("command", ["h2h", "partner"])
@pytest.mark.parametrize("mode", MODES)
def test_comparisons_work_for_every_mode(monkeypatch, command, mode):
    monkeypatch.setenv("CURRENT_SEASON_MK8DX", "16")
    embed = run(command, name1="alice", name2="bob", game_mode=mode).embed
    assert embed.title.endswith(f" - {cfg.label(mode)}")


@pytest.mark.parametrize(
    ("mode", "season", "message"),
    [
        ("mk8dx", 3, "MK8DX stats are only available from Season 4 onwards."),
        ("24p", 0, "MKWorld stats are only available from Season 1 onwards."),
    ],
)
def test_first_season_depends_on_the_game(mode, season, message):
    assert run("stats", season=season, game_mode=mode).content == message


def test_card_names_the_game():
    world = build_card_data(PLAYERS["alice"], 4, "12p")
    mk8dx = build_card_data(PLAYERS["alice"], 8, "mk8dx")
    assert world.subtitle == "JP · Season 4 · 12p"
    assert mk8dx.subtitle == "JP · Season 8 · MK8DX"
    assert len(mk8dx.bands) == len(world.bands) == 10
    assert mk8dx.bands != world.bands


@pytest.mark.parametrize("mode", MODES)
def test_calc_links_to_the_game_of_the_table(monkeypatch, mode):
    async def fetch_table(table_id):
        return {**table(200, verified=False), "game": cfg.api_game(mode)}

    monkeypatch.setattr(matches.api, "fetch_table", fetch_table)
    assert run("calc", table_id="200").embed.url == cfg.table_url(200, mode)
