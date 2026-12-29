"""Turn two API players into the numbers shown on the head-to-head card."""

import datetime as dt
from dataclasses import dataclass

from common import constants, data_handler
from common import game_config as cfg
from common.formats import derive_format
from common.stats_card.data import mean, rank_bands

RECENT = 5


@dataclass
class BiggestWin:
    margin: int
    score: int
    other_score: int
    date: str
    tier: str


@dataclass
class Side:
    name: str
    country: str | None
    mmr: int
    rank: str
    band: str
    position: int | None
    wins: int
    average: float
    biggest_win: BiggestWin | None
    # When and to what the MMR changed, oldest first
    history: list[tuple[dt.datetime, int]]
    team_average: float | None


@dataclass
class Meeting:
    date: str
    format: str
    ranks: tuple[int, int]
    scores: tuple[int, int]


@dataclass
class Comparison:
    """One line of the season table. ``leader`` is 0, 1 or None."""

    label: str
    values: tuple[str, str]
    leader: int | None


@dataclass
class H2HData:
    title: str
    sides: tuple[Side, Side]
    matches: int
    ties: int
    season: list[Comparison]
    bands: list[tuple[int, str]]
    # Newest first
    meetings: list[Meeting]
    team_events: int
    team_wins: int
    team_losses: int


def _day(event: dict) -> str:
    day = dt.date.fromisoformat(event["time"][:10])
    return f"{day:%b} {day.day}"


def _biggest_win(own: list[dict], other: list[dict]) -> BiggestWin | None:
    """The match with the largest lead in score; the newest one if tied."""
    event, rival = max(zip(own, other), key=lambda e: e[0]["score"] - e[1]["score"])
    margin = event["score"] - rival["score"]
    if margin <= 0:
        return None
    return BiggestWin(
        margin=margin,
        score=event["score"],
        other_score=rival["score"],
        date=_day(event),
        tier=event.get("tier") or "?",
    )


def _compare(label: str, values: list, text) -> Comparison:
    shown = tuple("N/A" if value is None else text(value) for value in values)
    # Do not mark a leader when both values look the same on the card
    decided = None not in values and shown[0] != shown[1] and label != "Events"
    leader = int(values[1] > values[0]) if decided else None
    return Comparison(label, shown, leader)


def _season_table(players, events) -> list[Comparison]:
    def field(key):
        return [player.get(key) for player in players]

    def count(value):
        return f"{value:,}"

    def signed(value):
        return f"{'+' if value >= 0 else '−'}{abs(value):,}"

    def percent(value):
        return f"{value * 100:.1f}%"

    def average(value):
        return f"{value:.1f}"

    changes = [player["mmrChanges"] for player in players]
    gains = [change[0]["newMmr"] - change[-1]["newMmr"] for change in changes]
    firsts = [sum(e.get("rank") == 1 for e in own) for own in events]
    return [
        _compare("Peak MMR", field("maxMmr"), count),
        _compare("Season gain", gains, signed),
        _compare("Win rate", field("winRate"), percent),
        _compare("Avg score", field("averageScore"), average),
        _compare("Last 10 avg", field("averageLastTen"), average),
        _compare("Top score", [max(e["score"] for e in own) for own in events], count),
        _compare("1st places", firsts, count),
        _compare("Events", [len(own) for own in events], count),
    ]


def build_h2h_data(
    player1: dict, player2: dict, opponent_ids: list[int], season: int, game_mode: str
) -> H2HData:
    """``opponent_ids`` are the matches against each other, newest first.

    There must be at least one. Every other shared match counts as teammates.
    """
    players = (player1, player2)
    events = [data_handler.get_table_events(player) for player in players]
    by_id = [{e["changeId"]: e for e in own if "changeId" in e} for own in events]
    against = [[own[cid] for cid in opponent_ids] for own in by_id]
    team_ids = (by_id[0].keys() & by_id[1].keys()) - set(opponent_ids)
    together = [[own[cid] for cid in team_ids] for own in by_id]
    bands = rank_bands(season, game_mode)

    sides = []
    for i, player in enumerate(players):
        own, other = against[i], against[1 - i]
        mmr = player["mmr"]
        sides.append(
            Side(
                name=player["name"],
                country=player.get("countryCode"),
                mmr=mmr,
                rank=player["rank"],
                band=constants.get_rank(mmr, season, game_mode).split()[0],
                position=player.get("overallRank"),
                wins=sum(a["rank"] < b["rank"] for a, b in zip(own, other)),
                average=mean([e["score"] for e in own]),
                biggest_win=_biggest_win(own, other),
                history=[
                    (dt.datetime.fromisoformat(change["time"][:19]), change["newMmr"])
                    for change in reversed(player["mmrChanges"])
                ],
                team_average=mean([e["score"] for e in together[i]]),
            )
        )

    mode = game_mode if cfg.HAS_GAME_MODE_CHOICE else cfg.DISPLAY_NAME
    return H2HData(
        title=f"Season {season} · {mode}",
        sides=tuple(sides),
        matches=len(opponent_ids),
        ties=len(opponent_ids) - sides[0].wins - sides[1].wins,
        season=_season_table(players, events),
        bands=bands,
        meetings=[
            Meeting(
                date=_day(a),
                format=derive_format(a.get("numTeams"), game_mode),
                ranks=(a["rank"], b["rank"]),
                scores=(a["score"], b["score"]),
            )
            for a, b in list(zip(*against))[:RECENT]
        ],
        team_events=len(team_ids),
        team_wins=sum(e["mmrDelta"] > 0 for e in together[0]),
        team_losses=sum(e["mmrDelta"] < 0 for e in together[0]),
    )
