import asyncio
from types import SimpleNamespace

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer
from discord import app_commands

from API import get_lounge as api
from common import game_config as cfg

MODE = cfg.DEFAULT_GAME_MODE


def call(monkeypatch, handler, request):
    """Run ``request`` against a local server that answers with ``handler``."""

    async def main():
        app = web.Application()
        app.router.add_get("/{path:.*}", handler)
        async with TestServer(app) as server:
            monkeypatch.setattr(cfg, "SITE_URL", str(server.make_url("")).rstrip("/"))
            try:
                return await request()
            finally:
                await api.close()

    return asyncio.run(main())


@pytest.mark.parametrize("name", ["Alice", "a&season=1", "a#b", "a+b", "a b", "あ"])
def test_player_name_reaches_the_api_unchanged(monkeypatch, name):
    async def echo(request):
        return web.json_response({"path": request.path, **request.query})

    result = call(
        monkeypatch, echo, lambda: api.fetch_player_info_by_name(name, 3, MODE)
    )
    assert result == {
        "path": "/api/player/details",
        "name": name,
        "season": "3",
        "game": cfg.api_game(MODE),
    }


@pytest.mark.parametrize("status", [400, 404])
def test_unknown_items_return_none(monkeypatch, status):
    async def handler(_):
        return web.Response(status=status)

    assert call(monkeypatch, handler, lambda: api.fetch_table(1)) is None


@pytest.mark.parametrize("status", [429, 500, 503])
def test_api_failures_are_not_reported_as_missing(monkeypatch, status):
    async def handler(_):
        return web.Response(status=status)

    with pytest.raises(api.LoungeAPIError):
        call(monkeypatch, handler, lambda: api.fetch_table(1))


def test_unreachable_api(monkeypatch):
    monkeypatch.setattr(cfg, "SITE_URL", "http://127.0.0.1:1")

    async def fetch():
        try:
            await api.fetch_table(1)
        finally:
            await api.close()

    with pytest.raises(api.LoungeAPIError):
        asyncio.run(fetch())


def test_slow_api(monkeypatch):
    async def handler(_):
        await asyncio.sleep(1)

    monkeypatch.setattr(api, "HTTP_TIMEOUT", api.aiohttp.ClientTimeout(total=0.05))
    with pytest.raises(api.LoungeAPIError):
        call(monkeypatch, handler, lambda: api.fetch_table(1))


@pytest.mark.parametrize(
    ("original", "text"),
    [
        (api.LoungeAPIError("table: 503"), "Lounge API is not responding"),
        (KeyError("prevMmr"), "unexpected error"),
    ],
)
def test_users_are_told_when_the_api_is_down(original, text):
    import main

    sent = []

    async def send(message, **_):
        sent.append(message)

    command = SimpleNamespace(name="table")
    interaction = SimpleNamespace(
        command=command,
        user=SimpleNamespace(id=1),
        guild_id=1,
        response=SimpleNamespace(is_done=lambda: True),
        followup=SimpleNamespace(send=send),
    )
    error = app_commands.CommandInvokeError(command, original)
    asyncio.run(main.on_app_command_error(interaction, error))
    assert text in sent[0]


class Counter:
    """Answers every request and remembers them."""

    def __init__(self, answer=None, status=200):
        self.answer = answer or {"name": "Alice"}
        self.status = status
        self.paths = []
        self.connections = set()

    async def handle(self, request):
        self.paths.append(request.path_qs)
        self.connections.add(request.transport)
        await asyncio.sleep(0.01)
        return web.json_response(self.answer, status=self.status)


def fetch_alice(season=4, mode="24p"):
    return api.fetch_player_info_by_name("Alice", season, mode)


def test_running_and_recent_requests_for_a_player_are_shared(monkeypatch):
    server = Counter()

    async def request():
        await asyncio.gather(fetch_alice(), fetch_alice())
        return await fetch_alice()

    assert call(monkeypatch, server.handle, request) == server.answer
    assert len(server.paths) == 1


def test_different_requests_are_not_shared(monkeypatch):
    server = Counter()

    async def request():
        await fetch_alice()
        await fetch_alice(season=3)
        await fetch_alice(mode="mk8dx")
        await api.fetch_player_by_name("Alice", 4, "24p")
        await api.fetch_player_info_by_discord("Alice", 4, "24p")

    call(monkeypatch, server.handle, request)
    assert len(set(server.paths)) == len(server.paths) == 5


def test_players_are_fetched_again_after_a_while(monkeypatch):
    server = Counter()
    monkeypatch.setattr(api, "CACHE_TTL", 0)

    async def request():
        await fetch_alice()
        await fetch_alice()

    call(monkeypatch, server.handle, request)
    assert len(server.paths) == 2


@pytest.mark.parametrize("status", [404, 500])
def test_missing_players_and_failures_are_not_remembered(monkeypatch, status):
    server = Counter(status=status)

    async def request():
        for _ in range(2):
            try:
                assert await fetch_alice() is None
            except api.LoungeAPIError:
                assert status == 500

    call(monkeypatch, server.handle, request)
    assert len(server.paths) == 2


def test_tables_are_always_fetched_again(monkeypatch):
    server = Counter()

    async def request():
        await api.fetch_table(1)
        await api.fetch_table(1)

    call(monkeypatch, server.handle, request)
    assert len(server.paths) == 2
    assert len(server.connections) == 1  # the connection is reused


def test_only_a_few_players_are_kept(monkeypatch):
    monkeypatch.setattr(api, "CACHE_SIZE", 2)

    async def request():
        for name in "abc":
            await api.fetch_player_info_by_name(name, 4, "24p")
        return len(api._cache)

    assert call(monkeypatch, Counter().handle, request) == 2


def test_a_cancelled_command_does_not_stop_the_others(monkeypatch):
    server = Counter()

    async def request():
        first = asyncio.create_task(fetch_alice())
        second = asyncio.create_task(fetch_alice())
        await asyncio.sleep(0)
        first.cancel()
        return await second

    assert call(monkeypatch, server.handle, request) == server.answer
    assert len(server.paths) == 1
