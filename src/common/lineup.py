"""Read the players out of the posts that hosts copy, to make a table from them."""

import re

from common.predict import parse_room

# "!scoreboard 6 a, b, c ...", where the number is how many teams there are.
# A line break or the "Decide ..." text ends the names.
_SCOREBOARD_RE = re.compile(r"!scoreboard\s+(\d+)\s+(.+?)(?=\s*(?:\n|Decide\b|$))")

TABLE_LENGTH_LIMIT = 2000  # of a Discord message


def parse_lineup(text: str) -> tuple[list[str], int | None]:
    """The players and the number of teams, or None if the text does not say it.

    Accepts a "!scoreboard" command, a room post or only names with commas.
    """
    text = text.replace("`", "")
    match = _SCOREBOARD_RE.search(text)
    if match:
        teams, names = int(match[1]), match[2].split(",")
    else:
        try:
            room = parse_room(text)
        except ValueError:
            teams, names = None, text.split(",")
        else:
            teams, names = len(room), [n for team in room for n in team["names"]]
    return [" ".join(name.split()) for name in names if name.strip()], teams


def submit_text(
    players: list[tuple[str, int]], size: int | str = "size", tier: str = "tier"
) -> str:
    """The command that submits a table. Unknown parts are left to fill in."""
    lines = [f"!submit {size} {tier}", *(f"{name} {score}" for name, score in players)]
    return "\n".join(lines)


def empty_table(text: str) -> str | None:
    """A table without scores for the players in ``text``, or None without any."""
    names, teams = parse_lineup(text)
    if len(names) < 2:
        return None
    size = len(names) // teams if teams and len(names) % teams == 0 else "size"
    return submit_text([(name, 0) for name in names], size)
