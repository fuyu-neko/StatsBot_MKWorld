"""Arrange the card. Coordinates are layout units on a 1200 x 675 card."""

from PIL import Image

from common.stats_card.canvas import Canvas, load_emblem, load_flag, load_icon, mix
from common.stats_card.data import CardData, Row
from common.stats_card.theme import (
    BACKGROUND,
    BORDER,
    GAIN,
    LOSS,
    MUTED,
    RANK_COLORS,
    TEXT,
    WHITE,
    delta_color,
    fit_name,
    panel,
    plural,
    signed,
)

WIDTH, HEIGHT = 1200, 675

ROW_HEIGHT = 37
FIRST_ROW = 517


def _draw_player(canvas, data: CardData, color) -> None:
    panel(canvas, 24, 24, 402, 266)

    # Rank badge, right aligned
    emblem = load_emblem(data.rank)
    size = 22 if canvas.text_width(data.rank, 22, 700) < 110 else 18
    text_x = 52 if emblem else 15
    left = 398 - (canvas.text_width(data.rank, size, 700) + text_x + 15)
    badge = (left, 40, 398, 88)
    canvas.glow(badge, color, 11, 0.3)
    canvas.rectangle(badge, color, radius=11, opacity=0.18)
    canvas.rectangle(badge, color, radius=11, opacity=0.67, line=2)
    if emblem:
        canvas.picture(emblem, left + 8, 46, 36, 36)
    badge_color = mix(color, WHITE, 0.2)
    canvas.text(left + text_x, 64 + size * 0.35, data.rank, size, badge_color, 700)

    # Name and flag; the flag moves to the second line when the name is long
    flag = load_flag(data.country)
    room = left - 52 - 14
    beside = flag and canvas.text_width(data.name, 28, 700, -0.03) <= room - 46
    name, size = fit_name(canvas, data.name, room - 46 if beside else room)
    width = canvas.text(52, 76, name, size, TEXT, 700, spacing=-0.03)
    subtitle_x = 52
    if beside:
        canvas.picture(flag, 63 + width, 52, 35, 26, radius=5)
    elif flag:
        canvas.picture(flag, 52, 93, 24, 18, radius=3)
        subtitle_x = 84
    canvas.text(subtitle_x, 107, data.subtitle, 19, MUTED)

    digits = [(0.0, mix(color, WHITE, 0.42)), (1.0, color)]
    canvas.text(52, 189, f"{data.mmr:,}", 82, digits, 700, spacing=-0.035)

    # Progress to the next rank
    next_emblem = load_emblem(data.next_rank)
    end = 350 if next_emblem else 398
    canvas.rectangle((52, 216, end, 228), "#39424f", radius=6)
    filled = 52 + max(12, (end - 52) * data.progress)
    light = mix(color, WHITE, 0.35)
    canvas.horizontal_gradient((52, 216, filled, 228), color, light, radius=6)
    if next_emblem:
        canvas.picture(next_emblem, 360, 203, 38, 38)
    if data.next_rank:
        width = canvas.text(52, 264, f"{data.to_next:,}", 19, TEXT, 700)
        canvas.text(57 + width, 264, f"to {data.next_rank}", 19, MUTED)
    else:
        canvas.text(52, 264, "Highest rank", 19, MUTED)


def _draw_pill(canvas, x, parts: list[tuple[str, bool]]) -> float:
    """Draw (text, highlighted) parts in a pill and return its width."""
    widths = [canvas.text_width(t, 17, 700 if bold else 400) for t, bold in parts]
    width = sum(widths) + 27
    box = (x, 44, x + width, 75)
    canvas.rectangle(box, "#262f3c", radius=9)
    canvas.rectangle(box, BORDER, radius=9, line=1.5)
    x += 13.5
    for text, bold in parts:
        weight = 700 if bold else 400
        x += canvas.text(x, 65, text, 17, TEXT if bold else MUTED, weight)
    return width


def _draw_history(canvas, data: CardData, total_players: int | None) -> None:
    panel(canvas, 440, 24, 736, 266)
    # The period can name a tier, a format and a partner, so make long ones fit.
    size = 21
    while size > 12 and canvas.text_width(data.period, size, 700) > 570:
        size -= 1
    x = 466 + canvas.text(466, 67, data.period, size, TEXT, 700) + 17
    if data.position and x < 850:
        parts = [("Overall ", False), (f"#{data.position:,}", True)]
        if total_players and total_players >= data.position:
            parts.append((f" of {total_players:,}", False))
        x += _draw_pill(canvas, x, parts) + 10
    if data.whole_season:
        number, word = plural(data.events, "event").split(" ")
        _draw_pill(canvas, x, [(number, True), (f" {word}", False)])
    color = delta_color(data.net)
    canvas.text(1149, 67.7, signed(data.net), 26, color, 700, "right")
    _draw_chart(canvas, data)


def _draw_chart(canvas, data: CardData) -> None:
    left, top, right, bottom = plot = (526, 90, 1154, 272)
    line_left, line_right, line_top, line_bottom = 538, 1034, 128, 258
    history = data.history

    # Include rank boundaries that are close to the line
    low, high = min(history), max(history)
    spread = max(high - low, 400)
    bounds = [
        bound
        for bound, _ in data.bands
        if bound > 0 and low - 0.45 * spread <= bound <= high + 0.3 * spread
    ]
    low, high = min([low, *bounds]), max([high, *bounds])
    span = max(high - low, 1)
    if high >= data.bands[-1][0]:
        # Leave room for the longest rank name
        line_right = 1120 - canvas.text_width(data.bands[-1][1], 18, 600)

    def y_of(mmr):
        return line_bottom - (mmr - low) / span * (line_bottom - line_top)

    def rank_color(mmr):
        names = [name for bound, name in data.bands if bound <= mmr]
        return RANK_COLORS[names[-1] if names else data.bands[0][1]]

    def line_color(mmr):
        return mix(rank_color(mmr), WHITE, 0.3)

    step = (line_right - line_left) / max(len(history) - 1, 1)
    points = [(line_left + i * step, y_of(mmr)) for i, mmr in enumerate(history)]
    labels = []

    def draw_bands():
        ends = [bound for bound, _ in data.bands[1:]] + [float("inf")]
        for i, ((start, name), end) in enumerate(zip(data.bands, ends)):
            if (i > 0 and start > high) or end < low:
                continue
            band_top = top if end > high else y_of(end)
            band_bottom = bottom if start < low or i == 0 else y_of(start)
            if band_bottom <= band_top:
                continue
            color = RANK_COLORS[name]
            box = (left, round(band_top * 2) / 2, right, round(band_bottom * 2) / 2)
            canvas.rectangle(box, color, opacity=0.27)
            if band_bottom - band_top >= 22:
                labels.append(((band_top + band_bottom) / 2 + 6, name, color))
        for bound in bounds:
            y = y_of(bound)
            box = (left, y - 0.75, right, y + 0.75)
            canvas.rectangle(box, rank_color(bound), opacity=0.6)
        canvas.area(points, bottom, WHITE, 0.2)

    canvas.clipped(plot, 12, draw_bands)
    for y, name, color in labels:
        canvas.text(right - 14, y, name, 18, color, 600, "right")
    for bound in bounds:
        canvas.text(left - 10, y_of(bound) + 6, f"{bound:,}", 16, MUTED, align="right")

    # The line takes the colour of the rank held at each point
    colors = [(top, line_color(high))]
    for bound in sorted(bounds, reverse=True):
        colors.append((y_of(bound), line_color(bound - 1)))
    canvas.polyline(points, 4.5, (line_left - 4, top, line_right + 4, bottom), colors)

    canvas.disc(*points[-1], 7.5, line_color(history[-1]))
    if data.peak in history:
        x, y = points[history.index(data.peak)]
        # Smaller than the last point, so that both are visible at the same place
        canvas.disc(x, y, 6, WHITE)
        canvas.disc(x, y, 3.8, line_color(data.peak))
        text = f"Peak {data.peak:,}"
        x = min(max(x, left + 62), line_right - 10)
        # Keep clear of the rank names at the same height
        near = [name for label_y, name, _ in labels if abs(label_y - (y - 16)) < 20]
        if near:
            names = max(canvas.text_width(name, 18, 600) for name in near)
            x = min(x, right - 14 - names - 10 - canvas.text_width(text, 18, 700) / 2)
        canvas.text(x, y - 16, text, 18, TEXT, 700, "center")


def _draw_tiles(canvas, data: CardData) -> None:
    width, gap = 219.2, 14

    # Win rate
    panel(canvas, 24, 304, width, 130)
    canvas.ring(69, 369, 28, 7.7, 1, "#3a4250")
    canvas.ring(69, 369, 28, 7.7, data.win_rate, GAIN)
    canvas.text(110, 342, "Win rate", 19, MUTED)
    rate = f"{data.win_rate * 100:.1f}%"
    size = 36 if len(rate) < 6 else 33
    canvas.text(110, 382.5, rate, size, TEXT, 700, spacing=-0.02)
    record = [(f"{data.wins}W", GAIN), (f"{data.losses}L", LOSS)]
    if data.ties:
        record.append((f"{data.ties}T", MUTED))
    # Long records such as 120W 104L 12T must stay inside the tile
    size = 18
    while canvas.text_width(" ".join(text for text, _ in record), size) > 122:
        size -= 1
    x = 110
    for text, color in record:
        x += canvas.text(x, 409, text, size, color) + size / 3

    partner = data.partner_average
    comparison = f"{data.comparison_label}: {data.comparison:.1f}"
    first_places = "of " + plural(data.events, "event")
    tiles = [
        ("average", "Avg score", f"{data.average:.1f}", comparison),
        (
            "partner",
            "Partner avg",
            "N/A" if partner is None else f"{partner:.1f}",
            plural(data.team_events, "team event"),
        ),
        ("top", "Top score", str(data.top_score), "best event"),
        ("first", "1st places", str(data.first_places), first_places),
    ]
    for i, (icon, title, value, detail) in enumerate(tiles, start=1):
        x = 24 + i * (width + gap)
        panel(canvas, x, 304, width, 130)
        canvas.picture(load_icon(icon), x + 22, 322, 22, 22)
        canvas.text(x + 52, 340, title, 19, MUTED)
        canvas.text(x + 22, 383, value, 40, TEXT, 700, spacing=-0.02)
        detail_width = canvas.text(x + 22, 411.5, detail, 18, MUTED)
        if icon == "average":
            # Up when the more recent of the two averages is the higher one
            trend = data.comparison - data.average
            if not data.comparison_is_newer:
                trend = -trend
            if abs(trend) >= 0.05:
                arrow = load_icon("up" if trend > 0 else "down")
                canvas.picture(arrow, x + 28 + detail_width, 396, 18, 18)


def _draw_recent(canvas, recent: list[int]) -> None:
    panel(canvas, 24, 448, 258, 203)
    canvas.text(48, 488, f"Last {len(recent)}", 19, TEXT, 700)

    total = sum(recent)
    text, color = signed(total), delta_color(total)
    left = 258 - canvas.text_width(text, 21, 700) - 25
    canvas.rectangle((left, 465, 258, 499), color, radius=9, opacity=0.17)
    canvas.rectangle((left, 465, 258, 499), color, radius=9, opacity=0.47, line=1.5)
    canvas.text(left + 12.5, 489.5, text, 21, color, 700)

    canvas.rectangle((48, 572.3, 254, 573.8), "#465062")
    largest = max(1, *(abs(delta) for delta in recent))
    for i, delta in enumerate(recent):
        x, height = 48 + i * 21.2, max(4, abs(delta) / largest * 58)
        y = 572 - height if delta >= 0 else 574
        box = (x, y, x + 15, y + height)
        canvas.rectangle(box, delta_color(delta), radius=3.5)


def _draw_rules(canvas, left, right, count: int) -> None:
    for i in range(count):
        y = 492 + i * ROW_HEIGHT
        canvas.rectangle((left, y, right, y + 1.5), BORDER)


def _draw_table(canvas, left, right, columns, rows: list[Row]) -> None:
    """Columns are (title, right edge, function giving text, colour, weight)."""
    _draw_rules(canvas, left, right, len(rows))
    for title, x, _ in columns:
        canvas.text(x, 481, title, 17, MUTED, align="left" if x == left else "right")
    for i, row in enumerate(rows):
        y = FIRST_ROW + i * ROW_HEIGHT
        width = max(45, canvas.text_width(row.label, 15, 700) + 19)
        chip = (left, y - 16.5, left + width, y + 6.5)
        canvas.rectangle(chip, "#2c3543", radius=7)
        canvas.rectangle(chip, "#4a5567", radius=7, line=1.5)
        canvas.text(left + width / 2, y + 0.5, row.label, 15, TEXT, 700, "center")
        for _, x, cell in columns[1:]:
            text, color, weight = cell(row)
            canvas.text(x, y, text, 18, color, weight, "right")


def _draw_breakdowns(canvas, data: CardData) -> None:
    def average(row):
        return f"{row.average:.1f}", TEXT, 600

    panel(canvas, 296, 448, 344, 203)
    columns = [
        ("Format", 318, None),
        ("Events", 459, lambda row: (f"{row.events:,}", MUTED, 400)),
        ("Avg", 529.5, average),
        ("MMR", 618, lambda r: (signed(r.mmr_delta), delta_color(r.mmr_delta), 600)),
    ]
    _draw_table(canvas, 318, 618, columns, data.formats)

    panel(canvas, 654, 448, 250, 203)
    columns = [
        ("Tier", 676, None),
        ("Avg", 811, average),
        ("Win", 882, lambda row: (f"{row.win_rate * 100:.0f}%", TEXT, 600)),
    ]
    _draw_table(canvas, 676, 882, columns, data.tiers)


def _draw_records(canvas, data: CardData) -> None:
    panel(canvas, 918, 448, 258, 203)
    canvas.text(940, 482, "Performance Records", 19, TEXT, 700)
    gain, loss = data.largest_gain, data.largest_loss
    loss_text = "None" if loss is None else signed(loss)
    peak = "N/A" if data.peak is None else f"{data.peak:,}"
    records = [
        ("streak", "Streak", data.streak, TEXT),
        ("up", "Largest gain", signed(gain), delta_color(gain)),
        ("down", "Largest loss", loss_text, delta_color(loss)),
        ("peak", "Peak MMR", peak, TEXT if data.peak is not None else MUTED),
    ]
    _draw_rules(canvas, 940, 1154, len(records))
    for i, (icon, title, value, color) in enumerate(records):
        y = FIRST_ROW + i * ROW_HEIGHT
        canvas.picture(load_icon(icon), 940, y - 16, 20, 20)
        canvas.text(968, y, title, 18, MUTED)
        canvas.text(1154, y, value, 18, color, 600, "right")


def render(data: CardData, total_players: int | None = None) -> Image.Image:
    canvas = Canvas(WIDTH, HEIGHT, BACKGROUND)
    # Placement and unknown ranks take the colour of the player's MMR
    color = RANK_COLORS.get(data.rank.split()[0], RANK_COLORS[data.band])
    _draw_player(canvas, data, color)
    _draw_history(canvas, data, total_players)
    _draw_tiles(canvas, data)
    _draw_recent(canvas, data.recent)
    _draw_breakdowns(canvas, data)
    _draw_records(canvas, data)
    return canvas.image
