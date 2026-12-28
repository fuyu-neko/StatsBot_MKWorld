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
            return await request()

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
    with pytest.raises(api.LoungeAPIError):
        asyncio.run(api.fetch_table(1))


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
