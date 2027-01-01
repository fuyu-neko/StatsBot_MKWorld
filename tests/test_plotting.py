"""Smoke tests: every plot renders to a PNG without raising."""

import asyncio
import threading
import time

import pytest

from common import game_config as cfg
from common import plotting

PNG = b"\x89PNG\r\n\x1a\n"
COMMON = {"season": 4, "game_mode": cfg.DEFAULT_GAME_MODE}
PLAYER = {"player_name": "Player", "country_code": "JP"}
ROW = {
    "n": 5, "win_rate": 50.0, "avg_delta": 3.0, "total": 15, "avg_rank": 4.0,
    "avg_score": 90.0, "firsts": 1, "tops": 1, "bottoms": 1,
}  # fmt: skip


def assert_png(image):
    assert image.read(len(PNG)) == PNG


@pytest.mark.parametrize("history", [[5000, 5100], [5000 + i * 37 for i in range(200)]])
def test_mmr_plot(history):
    assert_png(plotting.create_plot(history, player_name="Player", **COMMON))


@pytest.mark.parametrize("partners", [None, [[70], [80], []]])
def test_scores_plot(partners):
    assert_png(
        plotting.create_scores_plot(
            scores=[80, 95, 110],
            average=95.0,
            tier=None,
            label="Last 3 Matches",
            partner_scores=partners,
            partner_average=75.0 if partners else None,
            **PLAYER,
            **COMMON,
        )
    )


def test_tiers_plot():
    rows = [{**ROW, "tier": tier} for tier in ("X", "A", "SQ")]
    assert_png(plotting.create_tiers_plot(tier_rows=rows, **PLAYER, **COMMON))


def test_formats_plot():
    rows = [{**ROW, "format": name} for name in ("FFA", "2v2")]
    assert_png(plotting.create_formats_plot(format_rows=rows, **PLAYER, **COMMON))


def test_other_commands_run_while_a_plot_is_drawn():
    async def main():
        started, finish = threading.Event(), threading.Event()

        def slow():
            started.set()
            assert finish.wait(5), "the event loop was blocked"
            return "image"

        plot = asyncio.create_task(plotting.draw(slow))
        while not started.is_set():
            await asyncio.sleep(0)
        finish.set()
        return await plot

    assert asyncio.run(main()) == "image"


def test_plots_are_drawn_one_at_a_time():
    running = []

    def plot():
        running.append(1)
        count = len(running)
        time.sleep(0.01)
        running.pop()
        return count

    async def main():
        return await asyncio.gather(*(plotting.draw(plot) for _ in range(5)))

    assert asyncio.run(main()) == [1] * 5
