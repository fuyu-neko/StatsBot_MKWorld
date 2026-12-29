"""Colours and small helpers shared by the cards."""

from common.stats_card.canvas import Canvas

BACKGROUND = "#0f1621"
PANEL = [(0.0, "#212936"), (1.0, "#1b222d")]
BORDER = "#3d4757"
TEXT = "#f8f9fb"
MUTED = "#aab3c1"
GAIN = "#45c088"
LOSS = "#f26a5e"
WHITE = "#ffffff"

# Brighter than the official rank colours, which are hard to read on dark panels.
RANK_COLORS = {
    "Iron": "#9a9aa3",
    "Bronze": "#d1935c",
    "Silver": "#bcc4cf",
    "Gold": "#e6c14e",
    "Platinum": "#4fbfb3",
    "Sapphire": "#6a9bf0",
    "Ruby": "#ee6a90",
    "Diamond": "#8ccdf0",
    "Master": "#a994f0",
    "Grandmaster": "#e8656a",
}


def signed(value: int | None) -> str:
    if value is None:
        return "N/A"
    return f"{'+' if value >= 0 else '−'}{abs(value):,}"


def delta_color(value: int | None) -> str:
    if value is None:
        return MUTED
    return GAIN if value >= 0 else LOSS


def plural(count: int, word: str) -> str:
    return f"{count:,} {word}{'' if count == 1 else 's'}"


def panel(canvas: Canvas, x, y, width, height) -> None:
    box = (x, y, x + width, y + height)
    canvas.rectangle(box, PANEL, radius=22)
    canvas.rectangle(box, BORDER, radius=22, line=2)


def fit_name(canvas: Canvas, name: str, room: float, size: int = 34):
    """Shrink the name down to 20, then shorten it."""

    def width(text):
        return canvas.text_width(text, size, 700, -0.03)

    while size > 20 and width(name) > room:
        size -= 1
    if width(name) > room:
        while len(name) > 1 and width(name + "…") > room:
            name = name[:-1]
        name += "…"
    return name, size
