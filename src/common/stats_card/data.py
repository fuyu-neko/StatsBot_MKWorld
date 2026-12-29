"""Turn an API player into the numbers shown on the card."""

import os
from dataclasses import dataclass

from common import constants, data_handler
from common import game_config as cfg
from common.formats import derive_format

MAX_ROWS = 4
RECENT = 10


@dataclass
class Row:
    label: str
    events: int
    average: float
    mmr_delta: int
    win_rate: float


@dataclass
class CardData:
    name: str
    country: str | None
    subtitle: str
    period: str
    whole_season: bool
    mmr: int
    rank: str
    band: str
    next_rank: str | None
    to_next: int
    progress: float
    position: int | None
    net: int
    # MMR over time, oldest first
    history: list[int]
    peak: int | None
    # Lower bound and name of every rank band, lowest first
    bands: list[tuple[int, str]]
    events: int
    wins: int
    losses: int
    ties: int
    win_rate: float
    average: float
    comparison_label: str
    comparison: float
    comparison_is_newer: bool
    partner_average: float | None
    team_events: int
    top_score: int
    first_places: int
    recent: list[int]
    formats: list[Row]
    tiers: list[Row]
    streak: str
    largest_gain: int | None
    largest_loss: int | None


def _mean(values: list) -> float | None:
    return sum(values) / len(values) if values else None


def _wins(events: list[dict]) -> int:
    return sum(e["mmrDelta"] > 0 for e in events)


def _rows(events: list[dict], label) -> list[Row]:
    """Group the events and keep the most played groups."""
    groups: dict[str, list[dict]] = {}
    for event in events:
        groups.setdefault(label(event), []).append(event)
    rows = [
        Row(
            label=name,
            events=len(group),
            average=_mean([e["score"] for e in group]),
            mmr_delta=sum(e["mmrDelta"] for e in group),
            win_rate=_wins(group) / len(group),
        )
        for name, group in groups.items()
    ]
    return sorted(rows, key=lambda row: -row.events)[:MAX_ROWS]


def _streak(events: list[dict]) -> str:
    """Current streak, from events ordered newest first."""

    def sign(event):
        return (event["mmrDelta"] > 0) - (event["mmrDelta"] < 0)

    latest = sign(events[0])
    if latest == 0:
        return "None"
    count = 0
    for event in events:
        if sign(event) != latest:
            break
        count += 1
    word = ("win", "wins") if latest > 0 else ("loss", "losses")
    return f"{count} {word[count != 1]}"


def _rank_bands(season: int, game_mode: str) -> list[tuple[int, str]]:
    # Sub-ranks such as "Gold 1" and "Gold 2" share one band.
    return [
        (bound, constants.get_rank(bound, season, game_mode).split()[0])
        for bound in constants.get_mmr_definition(season, game_mode)
    ]


def build_card_data(
    player: dict, season: int, game_mode: str, last: int | None = None
) -> CardData:
    """``last`` limits the card to the last N matches.

    The player must have at least one match.
    """
    events = data_handler.get_table_events(player)
    whole_season = not (last and last > 0)
    if not whole_season:
        events = events[:last]
    count = len(events)
    wins = _wins(events)
    losses = sum(e["mmrDelta"] < 0 for e in events)
    deltas = [e["mmrDelta"] for e in events]
    scores = [e["score"] for e in events]

    if whole_season:
        # Same sources as the classic style, so that both show the same values.
        history = [change["newMmr"] for change in reversed(player["mmrChanges"])]
        net = history[-1] - history[0]
        peak = player.get("maxMmr")
        average = player["averageScore"]
        partner_average = player.get("partnerAverage")
        largest_gain = player.get("largestGain")
        comparison_label, comparison = "last 10", player["averageLastTen"]
        current = str(season) == os.getenv("CURRENT_SEASON")
        period = "This season" if current else f"Season {season}"
    else:
        oldest = events[-1]
        history = [oldest["newMmr"] - oldest["mmrDelta"]]
        history += [e["newMmr"] for e in reversed(events)]
        net = sum(deltas)
        peak = max(e["newMmr"] for e in events)
        average = _mean(scores)
        partner_average = _mean([p for e in events for p in e.get("partnerScores", [])])
        largest_gain = max(deltas)
        comparison_label, comparison = "season", player["averageScore"]
        period = f"Last {count} match" + ("es" if count != 1 else "")

    mmr = player["mmr"]
    bands = _rank_bands(season, game_mode)
    index = max((i for i, (bound, _) in enumerate(bands) if bound <= mmr), default=0)
    band_start, band = bands[index]
    if index + 1 < len(bands):
        next_start, next_rank = bands[index + 1]
        to_next = next_start - mmr
        progress = max(0.0, (mmr - band_start) / (next_start - band_start))
    else:
        next_rank, to_next, progress = None, 0, 1.0

    country = player.get("countryCode")
    mode = game_mode if cfg.HAS_GAME_MODE_CHOICE else cfg.DISPLAY_NAME
    return CardData(
        name=player["name"],
        country=country,
        subtitle=" · ".join(filter(None, (country, f"Season {season}", mode))),
        period=period,
        whole_season=whole_season,
        mmr=mmr,
        rank=player["rank"],
        band=band,
        next_rank=next_rank,
        to_next=to_next,
        progress=progress,
        position=player.get("overallRank"),
        net=net,
        history=history,
        peak=peak,
        bands=bands,
        events=count,
        wins=wins,
        losses=losses,
        ties=count - wins - losses,
        win_rate=wins / count,
        average=average,
        comparison_label=comparison_label,
        comparison=comparison,
        comparison_is_newer=whole_season,
        partner_average=partner_average,
        team_events=sum(bool(e.get("partnerScores")) for e in events),
        top_score=max(scores),
        first_places=sum(e.get("rank") == 1 for e in events),
        recent=deltas[:RECENT][::-1],
        formats=_rows(events, lambda e: derive_format(e.get("numTeams"), game_mode)),
        tiers=_rows(events, lambda e: e.get("tier") or "?"),
        streak=_streak(events),
        largest_gain=largest_gain,
        largest_loss=min(deltas) if min(deltas) < 0 else None,
    )
