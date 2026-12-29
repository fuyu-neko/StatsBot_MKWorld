"""Arrange the head-to-head card, 1200 x 760 layout units."""

from PIL import Image

from common.stats_card.canvas import Canvas, load_emblem, load_flag, mix
from common.stats_card.h2h import H2HData, Side
from common.stats_card.theme import (
    BACKGROUND,
    BORDER,
    GAIN,
    LOSS,
    MUTED,
    RANK_COLORS,
    TEXT,
    WHITE,
    fit_name,
    panel,
    plural,
)

WIDTH, HEIGHT = 1200, 760

LEFT, RIGHT = "#62aefc", "#ffb257"
COLORS = (LEFT, RIGHT)
TIE = "#8b95a5"


def _fit(canvas, text, room, size, weight=400, spacing=0.0) -> float:
    """The largest font size, up to ``size``, at which the text fits."""
    while size > 12 and canvas.text_width(text, size, weight, spacing) > room:
        size -= 1
    return size


def _ordinal(number: int) -> str:
    if 10 <= number % 100 <= 20:
        return f"{number}th"
    suffix = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{suffix}"


def _draw_side(canvas, side: Side, index: int) -> None:
    """Name, MMR and rank. The right player is a mirror image of the left."""
    x, name_color = (24, 794)[index], COLORS[index]
    align, direction = ("left", 1) if index == 0 else ("right", -1)
    panel(canvas, x, 24, 382, 170)
    color = RANK_COLORS.get(side.rank.split()[0], RANK_COLORS[side.band])

    edge = x + 24 if index == 0 else x + 358
    emblem = load_emblem(side.rank)
    if emblem:
        center = edge + direction * 54
        canvas.disc(center, 109, 57.5, color)
        canvas.disc(center, 109, 51, mix(color, WHITE, 0.12))
        canvas.picture(emblem, center - 54, 55, 108, 108)
        edge += direction * 126
    # Up to the inner margin of the panel
    room = 214 if emblem else 334

    flag = load_flag(side.country)
    name, size = fit_name(canvas, side.name, room - 47 if flag else room)
    width = canvas.text(edge, 78, name, size, name_color, 700, align, -0.03)
    if flag:
        flag_x = edge + width + 12 if index == 0 else edge - width - 47
        canvas.picture(flag, flag_x, 54, 35, 26, radius=5)
    digits = [(0.0, mix(color, WHITE, 0.42)), (1.0, color)]
    canvas.text(edge, 137, f"{side.mmr:,}", 54, digits, 700, align, -0.035)
    rank = side.rank + (f" · #{side.position:,}" if side.position else "")
    canvas.text(edge, 170, rank, _fit(canvas, rank, room, 20), MUTED, align=align)


def _draw_record(canvas, data: H2HData) -> None:
    panel(canvas, 420, 24, 360, 170)
    word = "match" if data.matches == 1 else "matches"
    title = f"Head to head · {data.matches:,} {word}"
    canvas.text(600, 55, title, 19.5, MUTED, 600, "center")
    wins = [side.wins for side in data.sides]
    for i, (x, align) in enumerate([(556, "right"), (644, "left")]):
        size = _fit(canvas, str(wins[i]), 112, 62, 700, -0.03)
        canvas.text(x, 118, str(wins[i]), size, COLORS[i], 700, align, -0.03)
    canvas.text(600, 97, str(data.ties), 30, TEXT, 700, "center")
    word = "tie" if data.ties == 1 else "ties"
    canvas.text(600, 118, word, 18, MUTED, align="center")

    # Share of each result; even a single match stays visible
    parts = [(wins[0], LEFT), (data.ties, TIE), (wins[1], RIGHT)]
    parts = [(count, color) for count, color in parts if count]
    room = 308 - 4 * (len(parts) - 1)
    widths = [max(9, room * count / data.matches) for count, _ in parts]
    widths[widths.index(max(widths))] -= sum(widths) - room
    x = 446
    for width, (_, color) in zip(widths, parts):
        canvas.rectangle((x, 133, x + width, 142), color, radius=4.5)
        x += width + 4

    canvas.text(600, 174, "Avg score", 19, MUTED, align="center")
    for i, (x, align) in enumerate([(446, "left"), (754, "right")]):
        average = f"{data.sides[i].average:.1f}"
        canvas.text(x, 175, average, 25, COLORS[i], 700, align)


def _draw_biggest_win(canvas, side: Side, index: int) -> None:
    x = (24, 607)[index]
    align, direction = ("left", 1) if index == 0 else ("right", -1)
    edge = x + 24 if index == 0 else x + 545
    panel(canvas, x, 208, 569, 71)
    win = side.biggest_win
    if win is None:
        canvas.text(edge, 251, "No match with a higher score", 19, MUTED, align=align)
        return
    width = canvas.text(
        edge, 257, f"+{win.margin}", 38, COLORS[index], 700, align, -0.03
    )
    x = edge + direction * (width + 20)
    canvas.text(x, 239, "Biggest win by score", 19.5, TEXT, 700, align)
    detail = f"{win.score} vs {win.other_score} · {win.date} · Tier {win.tier}"
    canvas.text(x, 264, detail, 19, MUTED, align=align)


def _draw_season(canvas, data: H2HData) -> None:
    panel(canvas, 24, 293, 560, 443)
    canvas.text(304, 329, data.title, 21, TEXT, 700, "center")
    for row, line in enumerate(data.season):
        y = 347 + row * 47.5
        canvas.text(304, y + 31, line.label, 19, MUTED, align="center")
        if row:
            canvas.rectangle((48, y, 560, y + 1.5), BORDER)
        for i, (x, align) in enumerate([(160, "right"), (448, "left")]):
            leads = line.leader == i
            text, weight = line.values[i], 700 if leads else 500
            color = mix(COLORS[i], WHITE, 0.25) if leads else TEXT
            if leads:
                width = canvas.text_width(text, 23, weight)
                start = x - width if align == "right" else x
                box = (start - 14, y + 7, start + width + 14, y + 41)
                canvas.rectangle(box, COLORS[i], radius=9, opacity=0.17)
                canvas.rectangle(box, COLORS[i], radius=9, opacity=0.55, line=1.5)
            canvas.text(x, y + 32, text, 23, color, weight, align)


def _draw_race(canvas, data: H2HData) -> None:
    """Both MMR lines over time, on top of the rank bands."""
    panel(canvas, 598, 293, 578, 217)
    canvas.text(622, 329, "MMR race", 21, TEXT, 700)
    left, top, right, bottom = plot = (676, 343, 1152, 494)
    line_left, line_right, line_top, line_bottom = 686, 1062, 357, 483

    changes = [change for side in data.sides for change in side.history]
    values = [mmr for _, mmr in changes]
    low, high = min(values), max(values)
    spread = max(high - low, 400)
    bounds = [
        bound
        for bound, _ in data.bands
        if bound > 0 and low - 0.2 * spread <= bound <= high + 0.2 * spread
    ]
    low, high = min([low, *bounds]), max([high, *bounds])
    span = max(high - low, 1)
    start = min(time for time, _ in changes)
    seconds = (max(time for time, _ in changes) - start).total_seconds() or 1

    def y_of(mmr):
        return line_bottom - (mmr - low) / span * (line_bottom - line_top)

    def x_of(time):
        share = (time - start).total_seconds() / seconds
        return line_left + share * (line_right - line_left)

    def draw_bands():
        ends = [bound for bound, _ in data.bands[1:]] + [float("inf")]
        for i, ((bound, name), end) in enumerate(zip(data.bands, ends)):
            band_top = top if end > high else y_of(end)
            band_bottom = bottom if bound < low or i == 0 else y_of(bound)
            if band_bottom > band_top:
                box = (left, round(band_top * 2) / 2, right, round(band_bottom * 2) / 2)
                canvas.rectangle(box, RANK_COLORS[name], opacity=0.2)
        names = dict(data.bands)
        for bound in bounds:
            y = y_of(bound)
            box = (left, y - 0.75, right, y + 0.75)
            canvas.rectangle(box, RANK_COLORS[names[bound]], opacity=0.5)

    canvas.clipped(plot, 12, draw_bands)
    previous = None
    for bound in bounds:
        # Skip labels that would overlap when the lines cross many ranks
        y = y_of(bound)
        if previous is None or previous - y >= 17:
            canvas.text(668, y + 6, f"{bound:,}", 16, MUTED, align="right")
            previous = y

    ends = []
    for i, side in enumerate(data.sides):
        points = [(x_of(time), y_of(mmr)) for time, mmr in side.history]
        clip = (line_left - 6, top, line_right + 10, bottom)
        canvas.polyline(points, 4, clip, [(top, COLORS[i])])
        ends.append(points[-1])
    for i, point in enumerate(ends):
        canvas.disc(*point, 6.5, COLORS[i])

    # Names next to the end of the lines, moved apart if they are too close
    heights = [y for _, y in ends]
    if abs(heights[0] - heights[1]) < 22:
        middle = sum(heights) / 2
        middle = min(max(middle, top + 22), bottom - 22)
        upper = 0 if heights[0] <= heights[1] else 1
        heights[upper], heights[1 - upper] = middle - 11, middle + 11
    for i, side in enumerate(data.sides):
        size = max(15, _fit(canvas, side.name, 74, 18, 700, -0.03))
        name, size = fit_name(canvas, side.name, 74, size)
        canvas.text(1076, heights[i] + 6, name, size, COLORS[i], 700, spacing=-0.03)


def _draw_meetings(canvas, data: H2HData) -> None:
    panel(canvas, 598, 524, 374, 212)
    count = len(data.meetings)
    title = "Last meeting" if count == 1 else f"Last {count} meetings"
    canvas.text(622, 559, title, 20, TEXT, 700)
    canvas.text(948, 559, "place, score", 16.5, MUTED, align="right")
    for row, meeting in enumerate(data.meetings):
        y = 592 + row * 31.5
        canvas.rectangle((622, y - 20.5, 948, y - 19), BORDER)
        canvas.text(622, y + 3, f"{meeting.date} · {meeting.format}", 17.5, MUTED)
        columns = [(782, 832, "right"), (948, 858, "left")]
        for i, (rank_x, score_x, align) in enumerate(columns):
            ahead = meeting.ranks[i] < meeting.ranks[1 - i]
            color, weight = (COLORS[i], 700) if ahead else (MUTED, 400)
            canvas.text(score_x, y + 3, str(meeting.scores[i]), 17.5, TEXT, 400, align)
            rank = _ordinal(meeting.ranks[i])
            canvas.text(rank_x, y + 3, rank, 18.5, color, weight, "right")
        canvas.text(845, y + 2, "–", 17, MUTED, align="center")


def _draw_teammates(canvas, data: H2HData) -> None:
    panel(canvas, 986, 524, 190, 212)
    canvas.text(1008, 559, "As teammates", 20, TEXT, 700, spacing=-0.02)
    if not data.team_events:
        canvas.text(1008, 621, "No matches", 19, MUTED)
        canvas.text(1008, 647, "together", 19, MUTED)
        return
    wins, losses = f"{data.team_wins}W", f"{data.team_losses}L"
    size = _fit(canvas, wins + losses, 136, 38, 700, -0.03)
    width = canvas.text(1008, 621, wins, size, GAIN, 700, spacing=-0.03)
    canvas.text(1018 + width, 621, losses, size, LOSS, 700, spacing=-0.03)
    canvas.text(1008, 651, plural(data.team_events, "event"), 19, MUTED)
    canvas.rectangle((1008, 669, 1154, 670.5), BORDER)
    canvas.text(1008, 693, "Avg score", 18, MUTED)
    for i, (x, align) in enumerate([(1008, "left"), (1154, "right")]):
        average = f"{data.sides[i].team_average:.1f}"
        canvas.text(x, 720, average, 23, COLORS[i], 700, align)


def render_h2h(data: H2HData) -> Image.Image:
    canvas = Canvas(WIDTH, HEIGHT, BACKGROUND)
    for i, side in enumerate(data.sides):
        _draw_side(canvas, side, i)
        _draw_biggest_win(canvas, side, i)
    _draw_record(canvas, data)
    _draw_season(canvas, data)
    _draw_race(canvas, data)
    _draw_meetings(canvas, data)
    _draw_teammates(canvas, data)
    return canvas.image
