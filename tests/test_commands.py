"""Run every command end to end against a fake API and a fake interaction."""

import asyncio
import copy
import datetime as dt
from types import SimpleNamespace

import pytest
from discord import app_commands

from cogs import compare
from cogs.activity import Activity
from cogs.breakdown import Breakdown
from cogs.compare import Compare
from cogs.matches import Matches
from cogs.mmr import MMR
from cogs.profile import Profile
from cogs.rankings import Rankings
from cogs.staff import Staff
from cogs.stats import Stats
from cogs.tables import Tables
from common import checks, data_handler
from common import game_config as cfg
from conftest import CHANNEL_ID, MODE

SEASON = 4
NUM_TEAMS = 2
CALLER_ID = 123456789012345678


def change(change_id, day, delta, new_mmr, score, rank, partner):
    return {
        "changeId": change_id,
        "reason": "Table",
        "time": f"2026-07-{day:02}T12:00:00Z",
        "mmrDelta": delta,
        "newMmr": new_mmr,
        "score": score,
        "rank": rank,
        "numTeams": NUM_TEAMS,
        "tier": "A",
        "partnerIds": [partner],
        "partnerScores": [70],
    }


def player(player_id, name, changes):
    return {
        # /player uses "id", /player/details uses "playerId"
        "id": player_id,
        "playerId": player_id,
        "mkcId": 10 + player_id,
        "name": name,
        "countryCode": "JP",
        "isHidden": False,
        "switchFc": "1111-2222-3333",
        "mmr": changes[0]["newMmr"],
        "maxMmr": 5120,
        "rank": "Bronze",
        "eventsPlayed": 3,
        "winRate": 2 / 3,
        "winLossLastTen": "2-1",
        "gainLossLastTen": 70,
        "averageScore": 90.0,
        "averageLastTen": 90.0,
        "noSQAverageScore": 90.0,
        "noSQAverageLastTen": 90.0,
        "largestGain": 100,
        "nameHistory": [{"name": name, "changedOn": "2026-07-01T00:00:00Z"}],
        "mmrChanges": [
            *changes,
            {"reason": "Placement", "newMmr": 5000, "time": "2026-07-01T00:00:00Z"},
        ],
    }


# Newest first, like the API. Tables 101 and 103 are against each other,
# table 102 is played as partners.
PLAYERS = {
    "alice": player(
        1,
        "Alice",
        [
            change(103, 4, 50, 5070, 100, 1, 9),
            change(102, 3, -80, 5020, 80, 2, 2),
            change(101, 2, 100, 5100, 90, 1, 9),
        ],
    ),
    "bob": player(
        2,
        "Bob",
        [
            change(103, 4, -50, 4770, 60, 2, 9),
            change(102, 3, -80, 4820, 85, 2, 1),
            change(101, 2, -100, 4900, 70, 2, 9),
        ],
    ),
}


def table(table_id, verified=True):
    result = {
        "id": table_id,
        "game": cfg.api_game(MODE),
        "format": "6v6",
        "tier": "A",
        "numPlayers": 12,
        "numTeams": 2,
        "createdOn": "2026-07-04T11:00:00Z",
        "teams": [
            {
                "rank": team + 1,
                "scores": [
                    {
                        "playerName": f"P{team}{i}",
                        "prevMmr": 5000,
                        "newMmr": 5100 - 200 * team,
                        "delta": 100 - 200 * team,
                        "score": 90 - 10 * team,
                    }
                    for i in range(6)
                ],
            }
            for team in range(2)
        ],
    }
    if verified:
        result["verifiedOn"] = "2026-07-04T12:00:00Z"
    return result


class FakeInteraction:
    """Records what the command sends and enforces Discord's response order."""

    current = None

    def __init__(self):
        FakeInteraction.current = self
        self.user = SimpleNamespace(id=CALLER_ID)
        self.channel_id = CHANNEL_ID
        self.channel = SimpleNamespace(id=CHANNEL_ID)
        self.sent = []
        self.deferred = False
        self.response = SimpleNamespace(
            defer=self._defer,
            send_message=self._respond,
            is_done=lambda: self.deferred or bool(self.sent),
        )
        self.followup = SimpleNamespace(send=self._follow_up)

    async def _defer(self, **_):
        assert not self.response.is_done(), "already responded"
        self.deferred = True

    async def _respond(self, content=None, **kwargs):
        assert not self.response.is_done(), "already responded"
        self.sent.append(SimpleNamespace(content=content, **kwargs))

    async def _follow_up(self, content=None, **kwargs):
        assert self.response.is_done(), "followup sent before a response"
        self.sent.append(SimpleNamespace(content=content, **kwargs))


def assert_responded():
    """Discord drops commands that call the API before responding (3s limit)."""
    assert FakeInteraction.current.response.is_done(), "API called before defer"


@pytest.fixture(autouse=True)
def fake_api(monkeypatch):
    async def by_name(name, season, game_mode):
        assert_responded()
        return copy.deepcopy(PLAYERS.get(name.lower()))

    async def by_discord(discord_id, season, game_mode):
        assert_responded()
        is_caller = discord_id == str(CALLER_ID)
        return copy.deepcopy(PLAYERS["alice"]) if is_caller else None

    async def fetch_table(table_id):
        assert_responded()
        table_id = int(table_id)
        if table_id == 404:
            return None
        result = table(table_id, verified=table_id not in (200, 201, 202))
        if table_id == 201:
            # The API omits the MMR fields for players without a placement.
            for team in result["teams"]:
                del team["scores"][0]["prevMmr"]
        if table_id == 202:
            for team in result["teams"]:
                for score in team["scores"]:
                    score["prevMmr"] = 40
        return result

    async def season_stats(season, game_mode):
        return {"totalPlayers": 2000}

    api = data_handler.api_lounge
    for prefix in ("fetch_player", "fetch_player_info"):
        monkeypatch.setattr(api, f"{prefix}_by_name", by_name)
        monkeypatch.setattr(api, f"{prefix}_by_discord", by_discord)
    monkeypatch.setattr(api, "fetch_table", fetch_table)
    monkeypatch.setattr(api, "fetch_season_stats", season_stats)


COGS = (
    Activity, Breakdown, Compare, Matches, MMR, Profile, Rankings, Staff, Stats, Tables
)  # fmt: skip


def run(command_name, /, **kwargs):
    interaction = FakeInteraction()
    cog = next(cog for cog in COGS if hasattr(cog, command_name))
    command = getattr(cog, command_name)
    asyncio.run(command.callback(cog(bot=None), interaction, **kwargs))
    assert len(interaction.sent) == 1
    return interaction.sent[0]


def fields(message):
    return {field.name: field.value for field in message.embed.fields}


PLAYER_COMMANDS = {
    "stats": f"S{SEASON} Stats - {cfg.label(MODE)}",
    "mmr": f"S{SEASON} MMR - {cfg.label(MODE)}",
    "averagemmr": f"S{SEASON} Average MMR - {cfg.label(MODE)}",
    "peakmmr": f"S{SEASON} Peak MMR - {cfg.label(MODE)}",
    "tiers": f"S{SEASON} Tiers - {cfg.label(MODE)}",
    "fs": f"S{SEASON} Formats - {cfg.label(MODE)}",
    "scores": f"S{SEASON} Scores | In the Last 3 Matches",
    "streak": f"S{SEASON} Streaks - {cfg.label(MODE)}",
    "wd": f"S{SEASON} Weekly Data - {cfg.label(MODE)}",
    "md": f"S{SEASON} Monthly Data - {cfg.label(MODE)}",
    "namelog": "Namelog for Alice",
    "fc": "Friend Code for Alice",
    "lastmatch": "Table ID: 103",
    "base": f"S{SEASON} Base MMR - {cfg.label(MODE)}",
    "rank": f"S{SEASON} Rank - {cfg.label(MODE)}",
    "events": f"S{SEASON} Events Played - {cfg.label(MODE)}",
    "strikes": f"Strikes for Alice - {cfg.display_name(MODE)}",
    "peak": f"S{SEASON} Peak MMR - {cfg.label(MODE)}",
    "ts": f"S{SEASON} Tiers - {cfg.label(MODE)}",
    "lm": "Table ID: 103",
}


@pytest.mark.parametrize(("name", "title"), PLAYER_COMMANDS.items())
def test_player_command_defaults_to_the_caller(name, title):
    assert run(name).embed.title == title


@pytest.mark.parametrize(
    "name", [n for n in PLAYER_COMMANDS if n not in ("lastmatch", "lm")]
)
def test_unknown_player_is_reported(name):
    argument = "names" if name in ("mmr", "base", "rank", "events") else "name"
    message = run(name, **{argument: "nobody"})
    assert message.content == "Player 'nobody' not found."


def test_stats_values():
    values = fields(run("stats", name="alice"))
    assert values["MMR"] == "5070"
    assert values["Win Rate"] == "66.7%"


def test_stats_last_only_uses_recent_matches():
    values = fields(run("stats", name="alice", last=2))
    assert values["Events Played"] == "2"
    assert values["W/L Record"] == "1W-1L（-30）"
    assert values["Avg. Score"] == "90.0"


def test_mmr_for_several_players():
    values = fields(run("mmr", names="alice, bob, nobody"))
    assert "5070" in values["Alice"]
    assert "Not Found" in values["nobody"]
    assert "4920.00" in values["Average MMR"]


def test_streak_values():
    values = fields(run("streak", name="bob"))
    assert "3 matches (-230 MMR)" in values["Current Loss Streak"]
    assert "None" in values["Longest Win Streak"]


def test_monthly_counts():
    values = fields(run("md", name="alice"))
    assert values == {"Events Played: 3 (+70 MMR)": "2026-07: 3 (+70 MMR)"}


@pytest.mark.parametrize(
    ("timezone", "month"), [("UTC", "2026-06"), ("JST", "2026-07")]
)
def test_events_are_grouped_in_the_requested_timezone(monkeypatch, timezone, month):
    event = change(101, 1, 100, 5100, 90, 1, 9)
    event["time"] = "2026-06-30T20:00:00Z"
    monkeypatch.setitem(PLAYERS, "carol", player(3, "Carol", [event]))
    values = fields(run("md", name="carol", timezone=timezone))
    assert list(values.values()) == [f"{month}: 1 (+100 MMR)"]


def test_weekly_fits_a_long_season_within_discord_limits(monkeypatch):
    first = dt.datetime(2025, 1, 6, 12, tzinfo=dt.UTC)
    events = []
    for week in reversed(range(60)):
        event = change(week, 1, -1000, 5000, 90, 1, 9)
        event["time"] = (first + dt.timedelta(weeks=week)).isoformat()
        events.append(event)
    monkeypatch.setitem(PLAYERS, "carol", player(3, "Carol", events))
    embed = run("wd", name="carol").embed
    assert all(len(field.value) <= 1024 for field in embed.fields)
    assert len(embed) <= 6000
    text = "\n".join(field.value for field in embed.fields)
    assert text.count("(-1000 MMR)") == 60


def test_daily_only_counts_the_last_14_days(monkeypatch):
    now = dt.datetime.now(dt.UTC)
    events = []
    for change_id, days_ago in ((103, 1), (102, 3), (101, 30)):
        event = change(change_id, 1, 10, 5000, 90, 1, 9)
        event["time"] = (now - dt.timedelta(days=days_ago)).isoformat()
        events.append(event)
    monkeypatch.setitem(PLAYERS, "carol", player(3, "Carol", events))
    message = run("dd", name="carol")
    assert message.embed.title == f"S{SEASON} Daily Data - {cfg.label(MODE)}"
    values = fields(message)
    assert list(values) == ["Events Played: 2 (+20 MMR)"]
    assert len(values["Events Played: 2 (+20 MMR)"].splitlines()) == 2


def test_daily_without_recent_matches(monkeypatch):
    event = change(101, 1, 10, 5000, 90, 1, 9)
    event["time"] = "2020-01-01T00:00:00Z"
    monkeypatch.setitem(PLAYERS, "carol", player(3, "Carol", [event]))
    assert "in the last 14 days" in run("dd", name="carol").content


def test_unknown_timezone_is_reported():
    assert "Unknown timezone 'XYZ'" in run("dd", timezone="XYZ").content


@pytest.mark.parametrize(
    ("name", "plot", "shared"),
    [("h2h", "create_h2h_plot", 2), ("partner", "create_partner_plot", 1)],
)
def test_two_player_commands(monkeypatch, name, plot, shared):
    captured = {}
    real_plot = getattr(compare, plot)

    def spy(**kwargs):
        captured.update(kwargs["stats"])
        return real_plot(**kwargs)

    monkeypatch.setattr(compare, plot, spy)
    message = run(name, name1="alice", name2="bob")
    assert "Alice" in message.embed.description
    assert message.file is not None
    assert captured["shared"] == shared


def test_comparing_a_player_to_themselves_is_rejected():
    assert "themselves" in run("h2h", name1="alice", name2="alice").content


def test_verified_table_shows_recorded_changes():
    values = fields(run("table", table_id="101"))
    assert "P00: 5000 --> 5100" in values["MMR Changes"]


def test_unverified_table_shows_expected_changes():
    values = fields(run("table", table_id="200"))
    assert "Unverified" in values["Verified On"]
    assert "P10: 5000 --> 4900 (-100)" in values["Expected MMR Changes"]


def test_calc():
    values = fields(run("calc", table_id="200"))
    assert "P00: 5000 --> 5100" in values["Expected MMR Changes"]


def test_calc_reports_players_without_mmr():
    message = run("calc", table_id="201")
    assert message.content == (
        "Can't calculate MMR changes. Players without MMR: P00, P10"
    )


def test_unverified_table_is_shown_when_players_have_no_mmr():
    values = fields(run("table", table_id="201"))
    assert values["Format"] == "6v6"
    assert values["Expected MMR Changes"] == (
        "Can't calculate MMR changes. Players without MMR: P00, P10"
    )


@pytest.mark.parametrize("name", ["table", "calc"])
def test_expected_mmr_does_not_drop_below_zero(name):
    value = fields(run(name, table_id="202"))["Expected MMR Changes"]
    assert "P00: 40 --> 140 (100)" in value
    assert "P10: 40 --> 0   (-100)" in value


@pytest.mark.parametrize("name", ["table", "calc"])
def test_missing_table_is_reported(name):
    assert run(name, table_id="404").content == "Table not found!"


def test_predict_finds_the_callers_team():
    room = " ".join(f"{i}. p{i} (5000 MMR)" for i in range(1, 12))
    message = run("predict", text=f"{room} 12. Alice (5000 MMR)")
    assert message.embed.title == "Predicted MMR Changes for Alice"
    assert "1st: +220" in message.embed.fields[0].value


def test_staff_data():
    values = fields(run("data", name="alice"))
    assert values["MKC ID"].startswith("[11](https://mkcentral.example.test/")
    assert values["Discord ID"] == "Null"


@pytest.mark.parametrize(
    ("role_ids", "in_guild", "error"),
    [
        ([2, 99], True, None),
        ([99], True, app_commands.MissingAnyRole),
        ([], True, app_commands.MissingAnyRole),
        ([2], False, app_commands.NoPrivateMessage),
    ],
)
def test_staff_data_requires_a_mod_role(monkeypatch, role_ids, in_guild, error):
    class Member(SimpleNamespace):
        pass

    monkeypatch.setattr(checks.discord, "Member", Member)
    user_type = Member if in_guild else SimpleNamespace
    user = user_type(roles=[SimpleNamespace(id=role_id) for role_id in role_ids])
    (check,) = Staff.data.checks

    if error is None:
        assert asyncio.run(check(SimpleNamespace(user=user)))
    else:
        with pytest.raises(error):
            asyncio.run(check(SimpleNamespace(user=user)))


@pytest.fixture
def deleted_match(monkeypatch):
    """Give both players a newest match that was deleted afterwards."""

    def with_deleted(original, partner):
        changed = copy.deepcopy(original)
        deleted = change(104, 5, 900, 5970, 180, 1, partner)
        reverted = {
            "changeId": 104,
            "reason": "TableDelete",
            "time": "2026-07-05T13:00:00Z",
            "mmrDelta": -900,
            "newMmr": original["mmr"],
        }
        changed["mmrChanges"] = [reverted, deleted, *changed["mmrChanges"]]
        return changed

    def use(partners=False):
        monkeypatch.setitem(
            PLAYERS, "alice", with_deleted(PLAYERS["alice"], 2 if partners else 9)
        )
        monkeypatch.setitem(
            PLAYERS, "bob", with_deleted(PLAYERS["bob"], 1 if partners else 9)
        )

    return use


def content(message):
    """Everything the user sees, including figures drawn in the plot."""
    embed = message.embed.to_dict()
    embed.pop("timestamp", None)
    file = getattr(message, "file", None)
    return embed, file and file.fp.read()


@pytest.mark.parametrize(
    ("command", "kwargs"),
    [
        ("stats", {"last": 10}),
        ("streak", {}),
        ("tiers", {}),
        ("fs", {}),
        ("scores", {}),
        ("wd", {}),
        ("md", {}),
        ("averagemmr", {}),
        ("h2h", {"name2": "bob"}),
        ("partner", {"name2": "bob"}),
    ],
)
def test_deleted_matches_are_ignored(deleted_match, command, kwargs):
    name = "name1" if "name2" in kwargs else "name"
    kwargs = {name: "alice", **kwargs}
    expected = content(run(command, **kwargs))
    deleted_match(partners=command == "partner")
    assert content(run(command, **kwargs)) == expected


def test_lastmatch_skips_deleted_matches(deleted_match):
    expected = run("lastmatch", name="alice").embed.url
    deleted_match()
    assert run("lastmatch", name="alice").embed.url == expected
    assert expected.endswith("/103")


@pytest.mark.parametrize(
    "command", ["stats", "streak", "tiers", "fs", "scores", "wd", "md"]
)
def test_player_without_a_country(monkeypatch, command):
    alice = copy.deepcopy(PLAYERS["alice"])
    del alice["countryCode"]
    monkeypatch.setitem(PLAYERS, "alice", alice)
    description = run(command, name="alice").embed.description
    assert description.startswith("### Alice")
    assert "[" not in description


def test_stats_of_a_player_with_only_sq_matches(monkeypatch):
    carol = player(3, "Carol", [change(101, 1, 100, 5100, 90, 1, 9)])
    del carol["noSQAverageScore"], carol["noSQAverageLastTen"]
    monkeypatch.setitem(PLAYERS, "carol", carol)
    values = fields(run("stats", name="carol"))
    assert values["Avg. Score (No SQ)"] == "N/A"
    assert values["Avg. Score Last10 (No SQ)"] == "N/A"


@pytest.mark.parametrize(
    ("command", "options"),
    [
        *((c, {}) for c in ("stats", "streak", "tiers", "fs", "scores", "wd", "md")),
        *(
            (c, {})
            for c in ("averagemmr", "peakmmr", "namelog", "lastmatch", "strikes")
        ),
        ("stats", {"style": "card"}),
        ("stats", {"last": 2}),
        ("stats", {"tier": "A", "partner": "bob"}),
        ("first", {"matches": 2}),
    ],
)
def test_commands_do_not_change_the_shared_player(monkeypatch, command, options):
    """Fetched players are cached, so a change would reach the next command."""
    shared = copy.deepcopy(PLAYERS["alice"])

    async def by_name(name, season, game_mode):
        return shared

    for name in ("fetch_player_by_name", "fetch_player_info_by_name"):
        monkeypatch.setattr(data_handler.api_lounge, name, by_name)
    run(command, name="alice", **options)
    assert shared == PLAYERS["alice"]


@pytest.mark.parametrize(
    ("command", "options"), [("h2h", {}), ("h2h", {"style": "card"}), ("partner", {})]
)
def test_comparisons_do_not_change_the_shared_players(monkeypatch, command, options):
    shared = copy.deepcopy(PLAYERS)

    async def by_name(name, season, game_mode):
        return shared[name]

    monkeypatch.setattr(data_handler.api_lounge, "fetch_player_info_by_name", by_name)
    run(command, name1="alice", name2="bob", **options)
    assert shared == PLAYERS
