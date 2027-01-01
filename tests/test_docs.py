"""Keep the documentation in step with the commands the bot registers."""

import re
from pathlib import Path

import pytest

from test_bot_setup import payloads  # noqa: F401

ROOT = Path(__file__).parent.parent
LANGUAGES = ["English", "日本語"]


def leaves(commands) -> dict[str, dict]:
    """Commands by their full name, such as "channel_game set"."""
    result = {}
    for name, payload in commands.items():
        groups = [o for o in payload["options"] if o["type"] == 1]
        if not groups:
            result[name] = payload
        for command in groups:
            result[f"{name} {command['name']}"] = command
    return result


def section(file: str, language: str) -> str:
    text = (ROOT / file).read_text(encoding="utf-8")
    return re.split(r"^## ", text, flags=re.M)[LANGUAGES.index(language) + 1]


@pytest.mark.parametrize("language", LANGUAGES)
def test_command_reference_lists_every_parameter(payloads, language):  # noqa: F811
    documented = {}
    for block in section("docs/COMMANDS.md", language).split("#### `/")[1:]:
        name = block.split("`")[0]
        rows = re.findall(r"^\| `(\w+)` \| (Yes|No) \|", block, flags=re.M)
        documented[name] = {
            parameter: required == "Yes" for parameter, required in rows
        }
    assert documented == {
        name: {o["name"]: o.get("required", False) for o in payload["options"]}
        for name, payload in leaves(payloads).items()
    }


@pytest.mark.parametrize("language", LANGUAGES)
def test_readme_lists_every_command(payloads, language):  # noqa: F811
    listed = re.findall(
        r"^\| `/([\w ]+)` \|", section("README.md", language), flags=re.M
    )
    assert sorted(listed) == sorted(leaves(payloads))


@pytest.mark.parametrize("file", ["README.md", "docs/COMMANDS.md"])
def test_relative_links_exist(file):
    path = ROOT / file
    links = re.findall(r"\]\((?!https?:|#)([^)]+)\)", path.read_text(encoding="utf-8"))
    assert [link for link in links if not (path.parent / link).exists()] == []
