import asyncio

import pytest

from common import data_handler


@pytest.mark.parametrize(
    ("search", "suffix", "value"),
    [
        ("1234-5678-9012", "fc", "1234-5678-9012"),
        ("123456789012345678", "discord", "123456789012345678"),
        ("4321", "mkcid", 4321),
        ("Some Player", "name", "Some Player"),
        ("1234-5678", "name", "1234-5678"),
    ],
)
@pytest.mark.parametrize("base", ["fetch_player", "fetch_player_info"])
def test_search_value_picks_the_right_lookup(monkeypatch, base, search, suffix, value):
    calls = []

    for kind in ("fc", "discord", "mkcid", "name"):

        async def fake(search_value, season, game_mode, kind=kind):
            calls.append((kind, search_value, season, game_mode))

        monkeypatch.setattr(data_handler.api_lounge, f"{base}_by_{kind}", fake)

    asyncio.run(getattr(data_handler, base)(search, 4, "12p"))
    assert calls == [(suffix, value, 4, "12p")]
